"""Tests for the pilot gate: a daily quota stops the whole tau2 run, and the projection picks go or the cut.
A fake provider stands in for every model, so nothing touches the network or spends quota."""

from pathlib import Path

import pytest
from tau2.data_model.message import AssistantMessage, ToolCall, ToolMessage, UserMessage
from tau2.data_model.simulation import SimulationRun, TerminationReason

from gatekeeper import bridge, llm
from gatekeeper.bridge import UNPARSED, RunPaused, provider_messages, tau2_tool_call
from gatekeeper.eval import run_trials
from gatekeeper.llm import DailyQuotaUsed, Gateway, Messages, ProviderReply, Tools
from gatekeeper.llm import ToolCall as GatewayToolCall
from gatekeeper.pilot import ConversationCost, TaskReport, choose_agent, decide, task_report

GEMINI = "gemini-3.5-flash-lite"
GROQ = "openai/gpt-oss-120b"
KIMI = "moonshotai/kimi-k3.1-pro"


class QuotaUsedProvider:
    """Every call hits a used-up daily quota, as Gemini's free tier does after 500 requests."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(
        self, model: str, messages: Messages, temperature: float, max_tokens: int | None, tools: Tools | None
    ) -> ProviderReply:
        self.calls += 1
        raise DailyQuotaUsed("429 GenerateRequestsPerDayPerProjectPerModel-FreeTier")


def no_wait(seconds: float) -> None:
    pass


def test_daily_quota_stops_the_whole_tau2_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    provider = QuotaUsedProvider()
    monkeypatch.setattr(llm, "_default_gateway", Gateway(tmp_path / "test.db", provider, sleep=no_wait))

    with pytest.raises(RunPaused, match="daily quota is used up"):
        run_trials(GEMINI, "no human", split="train", task_ids=["12", "15"], k=1)

    # tau2 retries a failed conversation and moves on to the next task; a quota stop must do neither.
    assert provider.calls == 1


def cost(agent_calls: float) -> ConversationCost:
    """One conversation of a Gemini agent: only its request count matters for Gemini's 500 requests/day.
    One write action per conversation, so the AI reviewer adds 20 x k calls (on Groq, the emptier quota)."""
    return ConversationCost(
        agent_calls=agent_calls,
        agent_tokens=agent_calls * 100,
        simulator_calls=8,
        simulator_tokens=8_000,
        write_actions=1,
    )


def test_projection_goes_cuts_k_then_drops_a_setup() -> None:
    # 20 tasks x 4 trials x 4 setups = 320 conversations x 3 calls = 960 Gemini calls: 1.92 days, fits.
    go = decide(GEMINI, cost(3), candidates=[GEMINI, GROQ])
    assert (go.go, go.k, len(go.setups), go.reviewer) == (True, 4, 4, GROQ)

    # 320 x 3.5 = 1,120 calls (2.24 days) is over; k=3: 240 x 3.5 = 840 calls fits.
    cut_k = decide(GEMINI, cost(3.5), candidates=[GEMINI, GROQ])
    assert (cut_k.go, cut_k.k, len(cut_k.setups)) == (True, 3, 4)

    # k=3: 240 x 4.5 = 1,080 calls is over; without "review every write action": 180 x 4.5 = 810 fits.
    cut_setup = decide(GEMINI, cost(4.5), candidates=[GEMINI, GROQ])
    assert (cut_setup.go, cut_setup.k) == (True, 3)
    assert cut_setup.setups == ["no human", "review money actions", "AI reviewer"]

    # 180 x 6 = 1,080 calls: even the smallest plan is over, so no go.
    assert decide(GEMINI, cost(6), candidates=[GEMINI, GROQ]).go is False


def test_the_ai_reviewer_is_never_the_agent_model() -> None:
    # kimi's NIM quota has no published cap, so as its own reviewer it would need 0 days and win on days alone.
    assert decide(KIMI, cost(3), candidates=[GEMINI, KIMI]).reviewer == GEMINI


def report(model: str, reward: float) -> TaskReport:
    """One finished pilot conversation with 10 agent calls, reliable tool calls and no write action."""
    return TaskReport(
        agent_model=model,
        task_id="12",
        reward=reward,
        termination="user_stop",
        wall_seconds=60.0,
        agent_calls=10,
        agent_input_tokens=1_000,
        agent_output_tokens=100,
        simulator_calls=5,
        simulator_input_tokens=500,
        simulator_output_tokens=50,
        cached_calls=0,
        rate_limit_retries=0,
        overloaded_retries=0,
        malformed_tool_calls=0,
        tool_call_turns=1,
        tool_call_turns_ok=1,
        write_actions=0,
        error=None,
    )


def test_the_chosen_agent_is_the_best_scorer_whose_plan_fits_the_quota_days() -> None:
    # Groq scores higher, but 10 agent calls x 180+ conversations is weeks of its 100 requests/day.
    reports = {GROQ: [report(GROQ, 1.0), report(GROQ, 1.0)], KIMI: [report(KIMI, 1.0), report(KIMI, 0.0)]}
    assert choose_agent(reports) == KIMI


def test_messages_sent_to_providers_carry_no_nulls() -> None:
    # NIM answered 400 "tool_calls: Value is not nullable" to tau2's raw messages in the first pilot run.
    text = AssistantMessage(role="assistant", content="Hi, how can I help?")
    call = AssistantMessage(role="assistant", tool_calls=[ToolCall(id="c1", name="get_user_details", arguments={})])
    assert provider_messages([text, call]) == [
        {"role": "assistant", "content": "Hi, how can I help?"},
        {
            "role": "assistant",
            "tool_calls": [
                {"id": "c1", "function": {"name": "get_user_details", "arguments": "{}"}, "type": "function"}
            ],
        },
    ]


def test_tool_calls_are_sent_back_with_their_provider_extra_content(monkeypatch: pytest.MonkeyPatch) -> None:
    # Gemini 3 answered 400 "Function call is missing a thought_signature" in pilot run 3.
    signature = {"google": {"thought_signature": "abc"}}
    monkeypatch.setitem(bridge.EXTRA_CONTENT, "c2", signature)
    call = AssistantMessage(role="assistant", tool_calls=[ToolCall(id="c2", name="get_user_details", arguments={})])
    assert provider_messages([call])[0]["tool_calls"][0]["extra_content"] == signature


def test_unreadable_tool_arguments_reach_tau2_as_unparsed() -> None:
    call = tau2_tool_call(GatewayToolCall(id="c3", name="get_user_details", arguments='{"user_id": '))
    assert call.arguments == {UNPARSED: '{"user_id": '}


def test_task_report_counts_calls_tool_turns_and_writes() -> None:
    def call(call_id: str, name: str, arguments: dict[str, object]) -> list[ToolCall]:
        return [ToolCall(id=call_id, name=name, arguments=arguments)]

    messages = [
        AssistantMessage(role="assistant", content="Hi! How can I help you today?"),  # tau2's greeting: no model call
        UserMessage(
            role="user",
            content="Cancel my trip.",
            usage={"prompt_tokens": 50, "completion_tokens": 5},
            raw_data={"cached": True, "retries": ["RateLimited"]},
        ),
        AssistantMessage(
            role="assistant",
            tool_calls=call("a", "get_user_details", {"user_id": "mia_1"}),
            usage={"prompt_tokens": 100, "completion_tokens": 10},
            raw_data={"cached": False, "retries": []},
        ),
        ToolMessage(id="a", role="tool", content="{...}", error=False),
        AssistantMessage(
            role="assistant",
            tool_calls=call("b", "get_reservation_details", {UNPARSED: "{"}),
            usage={"prompt_tokens": 200, "completion_tokens": 10},
            raw_data={"cached": False, "retries": ["Overloaded"]},
        ),
        ToolMessage(id="b", role="tool", content="Error: unexpected argument", error=True),
        # The conversation stopped before this write ran: no tool result, so the turn is not ok.
        AssistantMessage(
            role="assistant",
            tool_calls=call("c", "cancel_reservation", {"reservation_id": "4WQ150"}),
            usage={"prompt_tokens": 300, "completion_tokens": 10},
            raw_data={"cached": False, "retries": []},
        ),
    ]
    simulation = SimulationRun(
        id="s1",
        task_id="12",
        start_time="",
        end_time="",
        duration=9.0,
        termination_reason=TerminationReason.MAX_STEPS,
        messages=messages,
    )

    report = task_report("gemini-3.5-flash-lite", simulation)

    assert (report.agent_calls, report.agent_input_tokens, report.agent_output_tokens) == (3, 600, 30)
    assert (report.simulator_calls, report.simulator_input_tokens) == (1, 50)
    assert (report.cached_calls, report.rate_limit_retries, report.overloaded_retries) == (1, 1, 1)
    assert (report.malformed_tool_calls, report.tool_call_turns, report.tool_call_turns_ok) == (1, 3, 1)
    assert report.write_actions == 1
    assert (report.reward, report.termination, report.error) == (None, "max_steps", None)
