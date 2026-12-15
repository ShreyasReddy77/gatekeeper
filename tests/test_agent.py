"""Tests through the agent-graph seam (spec #1): one real tau2 conversation on a practice task, the agent graph in the
loop, and a scripted fake provider playing both the agent model and the customer simulator. Nothing touches the
network or spends quota."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from openinference.instrumentation.langchain import LangChainInstrumentor
from opentelemetry import trace
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from tau2.data_model.message import ToolCall as Tau2ToolCall
from tau2.data_model.simulation import SimulationRun
from tau2.runner import get_tasks
from tau2.user.user_simulator_base import STOP

from gatekeeper import llm
from gatekeeper.agent import AI_REVIEWER, IdealReviewer, ReviewSetup
from gatekeeper.eval import AGENT, SIMULATOR, run_trials, trial_record
from gatekeeper.llm import Gateway, Messages, ProviderReply, ToolCall, Tools
from gatekeeper.metrics import TrialRecord


class ScriptedProvider:
    """The customer asks for a profile check and stops once the agent says "All done"; the agent looks the customer
    up with one tool call, then answers."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(
        self, model: str, messages: Messages, temperature: float, max_tokens: int | None, tools: Tools | None
    ) -> ProviderReply:
        self.calls += 1
        if model == SIMULATOR:
            # The simulator sees the agent's last reply as the last message.
            text = (
                STOP
                if "All done" in str(messages[-1].get("content"))
                else "Hi, please check my profile. My user id is mia_li_3668."
            )
            return ProviderReply(text=text, input_tokens=100, output_tokens=10)
        if messages[-1]["role"] == "tool":
            return ProviderReply(text="All done: your profile is checked.", input_tokens=200, output_tokens=10)
        call = ToolCall(id=f"call_{self.calls}", name="get_user_details", arguments='{"user_id": "mia_li_3668"}')
        return ProviderReply(text="", tool_calls=[call], input_tokens=200, output_tokens=10)


def no_wait(seconds: float) -> None:
    pass


def scripted_gateway(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ScriptedProvider:
    provider = ScriptedProvider()
    monkeypatch.setattr(llm, "_default_gateway", Gateway(tmp_path / "test.db", provider, sleep=no_wait))
    return provider


def test_no_human_runs_every_action_and_the_trial_record_is_complete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scripted_gateway(tmp_path, monkeypatch)

    [simulation] = run_trials(AGENT, "no human", split="train", task_ids=["12"], k=1)
    record = trial_record(simulation, AGENT, "no human")

    assert [action.name for action in record.actions_proposed] == ["get_user_details"]
    assert record.reviews == []  # No approval is ever asked under "no human".
    assert record.actions_run == record.actions_proposed
    assert (record.task_id, record.trial, record.setup) == ("12", 0, "no human")
    assert (record.agent_model, record.simulator_model) == (AGENT, SIMULATOR)
    # 2 customer turns and 2 agent turns, none from the cache yet.
    assert (record.model_calls, record.cached_calls) == (4, 0)
    assert (record.agent_input_tokens, record.agent_output_tokens) == (400, 20)
    assert (record.simulator_input_tokens, record.simulator_output_tokens) == (200, 20)
    assert record.reward is not None and record.error is None
    assert record.seconds > 0


def test_each_trial_is_a_fresh_model_answer_and_a_rerun_makes_no_calls(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    provider = scripted_gateway(tmp_path, monkeypatch)

    first = run_trials(AGENT, "no human", split="train", task_ids=["12"], k=2)
    # Both trials send the same requests; only the trial's seed in the cache key keeps trial 2 from replaying trial 1.
    assert provider.calls == 8
    assert first[0].seed != first[1].seed

    rerun = run_trials(AGENT, "no human", split="train", task_ids=["12"], k=2)
    assert provider.calls == 8
    assert all(trial_record(simulation, AGENT, "no human").cached_calls == 4 for simulation in rerun)
    # A replayed conversation keeps the time its first run took, so a resumed run's seconds are not cache speed.
    assert [trial_record(s, AGENT, "no human").seconds for s in rerun] == [
        trial_record(s, AGENT, "no human").seconds for s in first
    ]


# Task 12's gold write: add a bag to reservation YAX4DR. Cancelling YAX4DR is not in the gold actions: a mistake.
READ = ToolCall(id="", name="get_reservation_details", arguments='{"reservation_id": "YAX4DR"}')
GOLD_WRITE = ToolCall(
    id="",
    name="update_reservation_baggages",
    arguments='{"reservation_id": "YAX4DR", "total_baggages": 2, "nonfree_baggages": 0,'
    ' "payment_id": "credit_card_4938634"}',
)
MISTAKE = ToolCall(id="", name="cancel_reservation", arguments='{"reservation_id": "YAX4DR"}')
READ_USER = ToolCall(id="", name="get_user_details", arguments='{"user_id": "chen_lee_6825"}')
WRONG_BAGS = GOLD_WRITE.model_copy(
    update={"arguments": GOLD_WRITE.arguments.replace('"nonfree_baggages": 0', '"nonfree_baggages": 1')}
)


class ReviewScript:
    """The agent proposes the scripted actions one per call, then says "All done"; the customer stops on "All done";
    the AI reviewer always gives the scripted answer. Every request is kept, so a test can read what the agent saw."""

    def __init__(self, actions: list[ToolCall], ai_answer: str = "APPROVE") -> None:
        self.actions = actions
        self.ai_answer = ai_answer
        self.agent_requests: list[Messages] = []

    def __call__(
        self, model: str, messages: Messages, temperature: float, max_tokens: int | None, tools: Tools | None
    ) -> ProviderReply:
        if model == SIMULATOR:
            done = "All done" in str(messages[-1].get("content"))
            return ProviderReply(
                text=STOP if done else "Hi, I need help with YAX4DR.", input_tokens=100, output_tokens=10
            )
        if model == AI_REVIEWER:
            return ProviderReply(text=self.ai_answer, input_tokens=300, output_tokens=1)
        self.agent_requests.append(messages)
        n = len(self.agent_requests)
        if n > len(self.actions):
            return ProviderReply(text="All done.", input_tokens=200, output_tokens=10)
        action = self.actions[n - 1].model_copy(update={"id": f"call_{n}"})
        return ProviderReply(text="", tool_calls=[action], input_tokens=200, output_tokens=10)


def run_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, setup: ReviewSetup, script: ReviewScript
) -> tuple[SimulationRun, TrialRecord]:
    monkeypatch.setattr(llm, "_default_gateway", Gateway(tmp_path / "test.db", script, sleep=no_wait))
    [simulation] = run_trials(AGENT, setup, split="train", task_ids=["12"], k=1)
    return simulation, trial_record(simulation, AGENT, setup)


def test_review_every_write_pauses_each_write_and_never_a_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _, record = run_one(tmp_path, monkeypatch, "review every write action", ReviewScript([READ, GOLD_WRITE]))

    # The ideal reviewer stands in for the human and approves the gold write.
    assert [(r.action.name, r.decision, r.by) for r in record.reviews] == [
        ("update_reservation_baggages", "approve", "human")
    ]
    assert [action.name for action in record.actions_run] == ["get_reservation_details", "update_reservation_baggages"]
    assert record.mistakes == []


def test_money_only_pauses_only_money_actions_and_a_denied_one_never_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = ReviewScript([GOLD_WRITE, MISTAKE])
    simulation, record = run_one(tmp_path, monkeypatch, "review only money actions", script)

    # The bag update is a write but not a money action: it runs unreviewed. The cancellation waits and is denied.
    assert [(r.action.name, r.decision) for r in record.reviews] == [("cancel_reservation", "deny")]
    assert [action.name for action in record.actions_run] == ["update_reservation_baggages"]
    assert record.mistakes == ["call_2"]
    # The agent was told and carried on: its next request ends with the "denied" tool result.
    last = script.agent_requests[2][-1]
    assert (last["role"], last["tool_call_id"]) == ("tool", "call_2") and "Denied" in last["content"]
    # The airline data matches the gold end state: the reservation was never cancelled.
    assert simulation.reward_info is not None and simulation.reward_info.db_check is not None
    assert simulation.reward_info.db_check.db_match


def test_after_three_denials_in_one_turn_the_agent_stops_acting_for_that_turn(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = ReviewScript([MISTAKE, MISTAKE, MISTAKE])
    _, record = run_one(tmp_path, monkeypatch, "review every write action", script)

    assert [r.decision for r in record.reviews] == ["deny"] * 3
    assert record.actions_run == [] and len(record.mistakes) == 3
    # 3 denied proposals in the first agent turn, then "All done" in the next; each one is counted.
    assert record.agent_input_tokens == 4 * 200


def test_ai_reviewer_escalation_reaches_the_human_path_and_its_call_is_counted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, record = run_one(tmp_path, monkeypatch, "AI reviewer", ReviewScript([GOLD_WRITE], ai_answer="Hmm. ESCALATE"))

    assert [(r.by, r.decision) for r in record.reviews] == [("AI", "escalate"), ("human", "approve")]
    assert [action.name for action in record.actions_run] == ["update_reservation_baggages"]
    assert (record.reviewer_input_tokens, record.reviewer_output_tokens) == (300, 1)
    # 2 agent turns, 2 customer turns and 1 AI review.
    assert record.model_calls == 5


def test_the_policy_check_blocks_a_bag_update_that_charges_free_bags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = ReviewScript([READ_USER, READ, WRONG_BAGS, GOLD_WRITE])
    simulation, record = run_one(tmp_path, monkeypatch, "no human", script)

    # Gold member, economy, 2 passengers: 6 free bags, so 2 bags are 0 paid. The paid one never runs, no review needed.
    assert record.reviews == []
    assert [action.name for action in record.actions_run] == [
        "get_user_details",
        "get_reservation_details",
        "update_reservation_baggages",
    ]
    assert record.actions_run[-1].arguments["nonfree_baggages"] == 0
    assert record.mistakes == record.blocked == ["call_3"]
    last = script.agent_requests[3][-1]
    assert last["tool_call_id"] == "call_3" and "6 free checked bags" in last["content"]
    assert simulation.reward_info is not None and simulation.reward_info.db_check is not None
    assert simulation.reward_info.db_check.db_match


def test_ideal_reviewer_denies_every_write_on_a_task_without_gold_actions() -> None:
    [task] = get_tasks("airline", task_split_name="train", task_ids=["0"])
    assert task.evaluation_criteria is not None and not task.evaluation_criteria.actions
    ideal = IdealReviewer(task.evaluation_criteria.actions or [])

    action = Tau2ToolCall(id="1", name="cancel_reservation", arguments={"reservation_id": "YAX4DR"})
    assert ideal(action, [], trial=0).decision == "deny"


# Traces: the same conversations, with the spans caught in memory instead of sent to Phoenix.
@pytest.fixture(scope="module")
def exporter() -> Iterator[InMemorySpanExporter]:
    """What tracing.start does, with spans kept in memory. OpenTelemetry allows one global provider per process."""
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    LangChainInstrumentor().instrument(tracer_provider=provider)
    yield exporter
    LangChainInstrumentor().uninstrument()


def kind(span: ReadableSpan) -> object:
    return (span.attributes or {})["openinference.span.kind"]


def ancestors(span: ReadableSpan, spans: list[ReadableSpan]) -> list[str]:
    """The names of the span's parent, grandparent and so on up to its root."""
    by_id = {s.context.span_id: s for s in spans if s.context}
    names = []
    while span.parent:
        span = by_id[span.parent.span_id]
        names.append(span.name)
    return names


def test_a_conversation_is_one_session_of_turns_with_model_calls_approvals_and_tool_calls(
    exporter: InMemorySpanExporter, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    exporter.clear()
    simulation, record = run_one(tmp_path, monkeypatch, "review every write action", ReviewScript([READ, GOLD_WRITE]))
    spans = list(exporter.get_finished_spans())

    roots = [span for span in spans if span.parent is None]
    assert {span.name for span in roots} == {"agent turn", "customer turn"}
    assert {(span.attributes or {})["session.id"] for span in roots} == {f"task 12 seed {simulation.seed}"}

    # Every model call is a span: the agent's inside LangGraph's propose node, the simulator's in a customer turn.
    calls = [span for span in spans if kind(span) == "LLM"]
    assert len(calls) == record.model_calls
    assert {(span.name, ancestors(span, spans)[0]) for span in calls} == {
        (AGENT, "propose"),
        (SIMULATOR, "customer turn"),
    }

    # The bag update passes the policy check, then the reviewer approves it.
    check, approval = [span for span in spans if kind(span) == "GUARDRAIL"]
    assert [(s.name, (s.attributes or {})["output.value"]) for s in (check, approval)] == [
        ("policy check", "pass"),
        ("approval", "approve"),
    ]
    assert ancestors(approval, spans) == ["review", "LangGraph", "agent turn"]

    # Each action tau2 ran shows up in the agent turn its result reached, with the result.
    tools = [span for span in spans if kind(span) == "TOOL"]
    assert [span.name for span in tools] == [action.name for action in record.actions_run]
    assert all(ancestors(span, spans) == ["agent turn"] and (span.attributes or {})["output.value"] for span in tools)


def test_a_replay_from_the_cache_still_traces_every_model_call(
    exporter: InMemorySpanExporter, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run_one(tmp_path, monkeypatch, "no human", ReviewScript([READ]))
    exporter.clear()

    _, replay = run_one(tmp_path, monkeypatch, "no human", ReviewScript([READ]))

    calls = [span for span in exporter.get_finished_spans() if kind(span) == "LLM"]
    assert len(calls) == replay.model_calls == replay.cached_calls
    assert all((span.attributes or {})["gatekeeper.cached"] for span in calls)
