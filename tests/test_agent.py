"""Tests through the agent-graph seam (spec #1): one real tau2 conversation on a practice task, the agent graph in the
loop, and a scripted fake provider playing both the agent model and the customer simulator. Nothing touches the
network or spends quota."""

from pathlib import Path

import pytest
from tau2.user.user_simulator_base import STOP

from gatekeeper import llm
from gatekeeper.eval import AGENT, SIMULATOR, run_trials, trial_record
from gatekeeper.llm import Gateway, Messages, ProviderReply, ToolCall, Tools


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
