"""Tests for the pilot gate: a daily quota stops the whole tau2 run, and the projection picks go or the cut.
A fake provider stands in for every model, so nothing touches the network or spends quota."""

from pathlib import Path

import pytest
from tau2.data_model.message import AssistantMessage, ToolCall

from gatekeeper import llm
from gatekeeper.bridge import EXTRA_CONTENT, RunPaused, provider_messages
from gatekeeper.llm import DailyQuotaUsed, Gateway, Messages, ProviderReply, Tools
from gatekeeper.pilot import ConversationCost, decide, run_practice_tasks

GEMINI = "gemini-3.5-flash-lite"
GROQ = "openai/gpt-oss-120b"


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
        run_practice_tasks(GEMINI, split="train", task_ids=["12", "15"])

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


def test_tool_calls_are_sent_back_with_their_provider_extra_content() -> None:
    # Gemini 3 answered 400 "Function call is missing a thought_signature" in pilot run 3.
    signature = {"google": {"thought_signature": "abc"}}
    EXTRA_CONTENT["c2"] = signature
    call = AssistantMessage(role="assistant", tool_calls=[ToolCall(id="c2", name="get_user_details", arguments={})])
    assert provider_messages([call])[0]["tool_calls"][0]["extra_content"] == signature
