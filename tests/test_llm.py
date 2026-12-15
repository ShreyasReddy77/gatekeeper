"""Tests for the AI gateway: cache, trial number, $0 budget, retry and daily quota. A fake provider stands in
for NVIDIA NIM, Gemini and Groq, so these tests never touch the network or spend quota."""

import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx2  # The HTTP library openai 3.x is built on.
import openai
import pytest

from gatekeeper import llm
from gatekeeper.llm import (
    BudgetSpent,
    DailyQuotaUsed,
    Gateway,
    Messages,
    OpenAICompatibleProvider,
    ProviderReply,
    RateLimited,
    ToolCall,
    Tools,
    cache_key,
)

MODEL = "openai/gpt-oss-120b"
HELLO = [{"role": "user", "content": "Say hello"}]


class FakeProvider:
    """Answers every request with a fixed reply and counts how often it was called."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(
        self, model: str, messages: Messages, temperature: float, max_tokens: int | None, tools: Tools | None
    ) -> ProviderReply:
        self.calls += 1
        return ProviderReply(text=f"Hello #{self.calls}", input_tokens=12, output_tokens=3)


def no_wait(seconds: float) -> None:
    pass


def test_two_identical_requests_make_one_provider_call_and_one_cache_hit(tmp_path: Path) -> None:
    provider = FakeProvider()
    gateway = Gateway(db_path=tmp_path / "test.db", provider=provider, sleep=no_wait)

    first = gateway.complete(MODEL, HELLO)
    second = gateway.complete(MODEL, HELLO)

    assert provider.calls == 1
    assert first.text == second.text == "Hello #1"
    assert (first.cached, second.cached) == (False, True)
    fresh, cached = gateway.call_log()
    assert (fresh.input_tokens, fresh.output_tokens, fresh.cost_usd, fresh.error) == (12, 3, 0.0, None)
    assert cached.cached is True


def test_another_trial_of_the_same_request_gets_a_fresh_answer_then_its_own_cache(tmp_path: Path) -> None:
    provider = FakeProvider()
    gateway = Gateway(db_path=tmp_path / "test.db", provider=provider, sleep=no_wait)

    trial_0 = gateway.complete(MODEL, HELLO, trial=0)
    trial_1 = gateway.complete(MODEL, HELLO, trial=1)
    trial_1_again = gateway.complete(MODEL, HELLO, trial=1)

    assert cache_key(MODEL, HELLO, 0.0, None, trial=0) != cache_key(MODEL, HELLO, 0.0, None, trial=1)
    assert (trial_0.text, trial_1.text) == ("Hello #1", "Hello #2")
    assert trial_1_again.cached is True and trial_1_again.text == "Hello #2"
    assert provider.calls == 2
    assert [row.trial for row in gateway.call_log()] == [0, 1, 1]


class SlowProvider(FakeProvider):
    def __call__(
        self, model: str, messages: Messages, temperature: float, max_tokens: int | None, tools: Tools | None
    ) -> ProviderReply:
        time.sleep(0.05)
        return super().__call__(model, messages, temperature, max_tokens, tools)


def test_a_cached_answer_reports_how_long_the_first_call_took(tmp_path: Path) -> None:
    gateway = Gateway(db_path=tmp_path / "test.db", provider=SlowProvider(), sleep=no_wait)

    first = gateway.complete(MODEL, HELLO)
    replayed = gateway.complete(MODEL, HELLO)

    assert first.latency_ms >= 50
    assert replayed.latency_ms == first.latency_ms
    assert gateway.call_log()[1].latency_ms < 50  # The log keeps what the replay itself took.


def test_with_no_budget_set_a_paid_call_is_refused_and_a_free_one_goes_through(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(llm.PRICES_USD_PER_MILLION, "paid-model", (0.30, 2.50))
    monkeypatch.delenv("LLM_BUDGET_USD", raising=False)
    provider = FakeProvider()
    gateway = Gateway(db_path=tmp_path / "test.db", provider=provider, sleep=no_wait)

    with pytest.raises(BudgetSpent, match="the limit is \\$0.00"):
        gateway.complete("paid-model", HELLO)
    gateway.complete(MODEL, HELLO)

    assert provider.calls == 1  # Only the free call reached a provider.
    refused, free = gateway.call_log()
    assert refused.error is not None and "BudgetSpent" in refused.error
    assert free.error is None


class RateLimitedOnce(FakeProvider):
    """Says "too many requests" the first time, then answers normally."""

    def __call__(
        self, model: str, messages: Messages, temperature: float, max_tokens: int | None, tools: Tools | None
    ) -> ProviderReply:
        if self.calls == 0:
            self.calls += 1
            raise RateLimited("429 Too Many Requests")
        return super().__call__(model, messages, temperature, max_tokens, tools)


def test_a_rate_limit_then_success_gives_one_answer_after_a_retry(tmp_path: Path) -> None:
    waits: list[float] = []
    gateway = Gateway(db_path=tmp_path / "test.db", provider=RateLimitedOnce(), sleep=waits.append)

    result = gateway.complete(MODEL, HELLO)

    assert result.text == "Hello #2"
    assert waits == [2.0]
    assert result.retries == ["RateLimited"]


def test_a_nim_rate_limit_waits_longer_before_its_retry(tmp_path: Path) -> None:
    waits: list[float] = []
    gateway = Gateway(db_path=tmp_path / "test.db", provider=RateLimitedOnce(), sleep=waits.append)

    gateway.complete("moonshotai/kimi-k3.1-pro", HELLO)

    assert waits == [15.0]


def test_a_429_that_names_a_daily_quota_stops_at_once_with_its_own_error(tmp_path: Path) -> None:
    def create(**request: Any) -> Any:
        response = httpx2.Response(429, request=httpx2.Request("POST", "https://example.com"))
        # Groq's real text, 8 Dec 2026 (Insider).
        raise openai.RateLimitError(
            "Rate limit reached on tokens per day (TPD): Limit 200000. Please try again in 8m12.912s.",
            response=response,
            body=None,
        )

    provider = OpenAICompatibleProvider()
    provider.clients["groq"] = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))  # type: ignore[assignment]
    waits: list[float] = []
    gateway = Gateway(db_path=tmp_path / "test.db", provider=provider, sleep=waits.append)

    with pytest.raises(DailyQuotaUsed, match="per day"):
        gateway.complete(MODEL, HELLO)

    assert waits == []
    (row,) = gateway.call_log()
    assert row.attempts == 1 and row.error is not None and "DailyQuotaUsed" in row.error


def test_a_504_gateway_timeout_is_retried_like_a_503(tmp_path: Path) -> None:
    tries = 0

    def create(**request: Any) -> Any:
        nonlocal tries
        tries += 1
        if tries == 1:
            # NIM's answer that ended conversation 15.2 of the #4 review-all run (llm_calls, 15 Dec).
            response = httpx2.Response(504, request=httpx2.Request("POST", "https://example.com"))
            raise openai.InternalServerError("Error code: 504", response=response, body=None)
        message = SimpleNamespace(content="Hello", tool_calls=None)
        usage = SimpleNamespace(prompt_tokens=12, completion_tokens=3)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)

    provider = OpenAICompatibleProvider()
    provider.clients["groq"] = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))  # type: ignore[assignment]
    gateway = Gateway(db_path=tmp_path / "test.db", provider=provider, sleep=no_wait)

    completion = gateway.complete(MODEL, HELLO)

    assert (completion.text, completion.retries) == ("Hello", ["Overloaded"])


WEATHER_TOOL: Tools = [{"type": "function", "function": {"name": "get_weather", "parameters": {"type": "object"}}}]


class ToolCallingProvider(FakeProvider):
    """Answers with one tool call and no text, as a model does when it decides to use a tool."""

    def __call__(
        self, model: str, messages: Messages, temperature: float, max_tokens: int | None, tools: Tools | None
    ) -> ProviderReply:
        self.calls += 1
        assert tools == WEATHER_TOOL  # The tools reach the provider unchanged.
        return ProviderReply(
            text="",
            tool_calls=[ToolCall(id="call_1", name="get_weather", arguments='{"city": "Hyderabad"}')],
            input_tokens=40,
            output_tokens=9,
        )


def test_tool_call_reply_is_returned_and_cached_with_its_tool_calls(tmp_path: Path) -> None:
    provider = ToolCallingProvider()
    gateway = Gateway(db_path=tmp_path / "test.db", provider=provider, sleep=no_wait)

    first = gateway.complete(MODEL, HELLO, tools=WEATHER_TOOL)
    again = gateway.complete(MODEL, HELLO, tools=WEATHER_TOOL)

    expected = [ToolCall(id="call_1", name="get_weather", arguments='{"city": "Hyderabad"}')]
    assert first.tool_calls == again.tool_calls == expected
    assert (first.cached, again.cached, provider.calls) == (False, True, 1)
    # The same messages without tools are another request, not a cache hit.
    assert cache_key(MODEL, HELLO, 0.0, None, tools=WEATHER_TOOL) != cache_key(MODEL, HELLO, 0.0, None)
