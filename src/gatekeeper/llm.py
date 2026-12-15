"""The AI gateway: every model call in Gatekeeper goes through Gateway.complete.

One call does five things: look in the cache, wait if the model's per-minute limit is near, call the
provider (retrying on 429, 503 and 504), save the answer, and write a log row. A 429 that names a daily
quota is not retried: it raises DailyQuotaUsed, so the run stops and a re-run continues from the cache.
All three providers speak the OpenAI format, so one `openai` client with a different base_url covers them.
Copied from Insider (CLAUDE.md: one llm.py reused across projects); changed: providers and models, the
budget cap is $0 by default (D47: free tiers only), and the cache key holds a trial number (pass^k needs
k real answers to the same request, not one answer replayed k times).
"""

import hashlib
import json
import os
import re
import sqlite3
import time
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any, Protocol

import openai
from dotenv import load_dotenv
from openinference.semconv.trace import OpenInferenceMimeTypeValues, OpenInferenceSpanKindValues, SpanAttributes
from opentelemetry import trace
from opentelemetry.util.types import AttributeValue
from pydantic import BaseModel

# OpenAI-format chat messages and tool definitions. Values are not all strings: an assistant turn can carry
# tool_calls, and a tool definition holds a JSON schema.
Messages = list[dict[str, Any]]
Tools = list[dict[str, Any]]

# Anchored to the project folder, so running from elsewhere never starts a fresh, empty cache.
DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "cache" / "gatekeeper.db"
MAX_ATTEMPTS = 5
FIRST_WAIT_SECONDS = 2.0
# NIM answered kimi with 429s at only ~1 request/min (pilot run 7): "busy", not "too fast". Wait longer, never call more.
NIM_FIRST_WAIT_SECONDS = 15.0

# Per-minute limits from MODELS.md: (requests, tokens). The pilot (D48) checks them against real 429s.
RATE_LIMITS: dict[str, tuple[int, int]] = {
    "nvidia/nemotron-3.5-lightning-30b-a3b": (40, 1_000_000),  # NIM shows only 40 req/min; token cap unknown.
    "gemini-3.5-flash-lite": (15, 250_000),
    "openai/gpt-oss-120b": (10, 8_000),
    "moonshotai/kimi-k3.1-pro": (40, 1_000_000),  # Same NIM 40 req/min (forum figure); token cap unknown.
}
# Groq: "on tokens per day (TPD)"; Gemini: "GenerateRequestsPerDayPerProjectPerModel-FreeTier".
PER_DAY = re.compile(r"per ?day", re.IGNORECASE)
# Groq: "try again in 12.18s" / "8m12.9s" / "308.5ms"; Gemini: "Please retry in 34.5s".
RETRY_IN = re.compile(r"(?:try again|retry) in (?:(\d+)m(?!s))?(?:([\d.]+)(ms|s))?", re.IGNORECASE)

# Records nothing until a tracer provider is set up (gatekeeper.tracing.start).
tracer = trace.get_tracer("gatekeeper")

# Which provider serves each model, and the .env name of its key. See MODELS.md for why these three.
PROVIDERS: dict[str, tuple[str, str]] = {
    "nvidia": ("https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
}
MODEL_PROVIDER = {
    "nvidia/nemotron-3.5-lightning-30b-a3b": "nvidia",  # Customer simulator candidate: its own quota.
    "gemini-3.5-flash-lite": "gemini",  # Only on a NEW free AI Studio project, never Insider's paid key (D47).
    "openai/gpt-oss-120b": "groq",
    "moonshotai/kimi-k3.1-pro": "nvidia",  # Agent candidate: NIM trial terms allow evaluation, not the live demo.
}
# US dollars per million (input, output) tokens. All free tiers; a model with a price is refused by the budget cap.
PRICES_USD_PER_MILLION = {model: (0.0, 0.0) for model in MODEL_PROVIDER}


class RateLimited(Exception):
    """A provider said "too many requests" (HTTP 429). Worth waiting and trying again."""

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after  # Seconds the provider asked us to wait, if it said.


class DailyQuotaUsed(Exception):
    """A 429 that names a per-day quota. Waiting seconds will not help, so the run stops; the same command
    run again later replays the done work from the cache and continues."""


class Overloaded(RateLimited):
    """The provider's servers are busy (HTTP 503) or timed out (504). Also worth waiting and trying again."""


class BudgetSpent(Exception):
    """A paid call when the spend logged since LLM_BUDGET_SINCE has reached LLM_BUDGET_USD (default $0, so any
    paid call). Not a pause: the run stops for good (D47: Rs 0)."""


class EmptyReply(Exception):
    """The provider answered with no text. Never cached, or every re-run would silently reuse the empty answer."""


class ToolCall(BaseModel):
    """One tool call a model asked for. arguments is the provider's raw JSON text, kept as sent, so a malformed
    call reaches the caller (and the pilot's count) instead of failing here."""

    id: str
    name: str
    arguments: str
    # Provider data that must be sent back with the call: Gemini 3 answers 400 to a replayed call without its
    # thought_signature (pilot run 3).
    extra_content: dict[str, Any] | None = None


class ProviderReply(BaseModel):
    """What a provider sends back for one request."""

    text: str
    tool_calls: list[ToolCall] = []
    input_tokens: int
    output_tokens: int


class Completion(BaseModel):
    """What the gateway gives back to the caller."""

    text: str
    tool_calls: list[ToolCall]
    model: str
    input_tokens: int
    output_tokens: int
    cached: bool
    retries: list[str]  # The error behind each retry ("RateLimited" = 429, "Overloaded" = 503/504); [] from the cache.
    latency_ms: float  # What the answering call took (no pacing or backoff waits) the first time, even when this answer is replayed from the cache.


class CallLogRow(BaseModel):
    """One row of the call log: one call to Gateway.complete."""

    created_at: str
    model: str
    trial: int
    input_tokens: int
    output_tokens: int
    latency_ms: float
    cost_usd: float
    cached: bool
    attempts: int
    error: str | None


class Provider(Protocol):
    def __call__(
        self, model: str, messages: Messages, temperature: float, max_tokens: int | None, tools: Tools | None
    ) -> ProviderReply: ...


class Gateway:
    def __init__(
        self,
        db_path: Path,
        provider: Provider,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.db_path = db_path
        self.provider = provider
        self.sleep = sleep
        self.clock = clock
        # Per model, the calls of the last minute: (when sent, tokens used). In memory: a re-run starts empty.
        self.sent: dict[str, list[tuple[float, int]]] = {}
        with self._db() as db:
            db.execute(
                """CREATE TABLE IF NOT EXISTS llm_cache (
                    key TEXT PRIMARY KEY,
                    model TEXT NOT NULL,
                    text TEXT NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )"""
            )
            # Caches made before tool calls existed lack this column; adding it keeps their rows.
            columns = [column[1] for column in db.execute("PRAGMA table_info(llm_cache)")]
            if "tool_calls" not in columns:
                db.execute("ALTER TABLE llm_cache ADD COLUMN tool_calls TEXT NOT NULL DEFAULT '[]'")
            # Rows cached before #6 did not keep their latency: they replay as 0 ms.
            if "latency_ms" not in columns:
                db.execute("ALTER TABLE llm_cache ADD COLUMN latency_ms REAL NOT NULL DEFAULT 0")
            db.execute(
                """CREATE TABLE IF NOT EXISTS llm_calls (
                    id INTEGER PRIMARY KEY,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    model TEXT NOT NULL,
                    trial INTEGER NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    latency_ms REAL NOT NULL,
                    cost_usd REAL NOT NULL,
                    cached INTEGER NOT NULL,
                    attempts INTEGER NOT NULL,
                    error TEXT
                )"""
            )

    @contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        """Open, commit and always close, so Windows never finds the file still locked."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db_path)) as db, db:
            yield db

    def complete(
        self,
        model: str,
        messages: Messages,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        trial: int = 0,
        use_cache: bool = True,
        tools: Tools | None = None,
    ) -> Completion:
        """trial: which of the k runs of a task this is. Same request, other trial: a fresh answer, cached on its own.
        With use_cache=False the call always reaches the provider and is not stored; it is still paced and logged.
        tools: OpenAI-format tool definitions; the model may answer with tool calls instead of text."""
        start = time.perf_counter()
        key = cache_key(model, messages, temperature, max_tokens, trial, tools)

        row = None
        if use_cache:
            with self._db() as db:
                row = db.execute(
                    "SELECT text, input_tokens, output_tokens, tool_calls, latency_ms FROM llm_cache WHERE key = ?",
                    (key,),
                ).fetchone()
        if row is not None:
            self._log(model, trial, row[1], row[2], start, cost=0.0, cached=True, attempts=0)
            return Completion(
                text=row[0],
                tool_calls=[ToolCall(**call) for call in json.loads(row[3])],
                model=model,
                input_tokens=row[1],
                output_tokens=row[2],
                cached=True,
                retries=[],
                latency_ms=row[4],
            )

        attempts = 0
        retries: list[str] = []
        try:
            self._check_budget(model)
            while True:
                attempts += 1
                self._pace(model, estimate_tokens(messages, tools))
                sent = self.clock()
                asked = time.perf_counter()  # Latency is the answering call only: no pacing or backoff waits.
                try:
                    reply = self.provider(model, messages, temperature, max_tokens, tools)
                    self.sent.setdefault(model, []).append((sent, reply.input_tokens + reply.output_tokens))
                    break
                except RateLimited as error:
                    if attempts == MAX_ATTEMPTS:
                        raise
                    retries.append(type(error).__name__)
                    # 2s, 4s, 8s, 16s (NIM: 15s ... 120s), or longer if the provider says so.
                    first = NIM_FIRST_WAIT_SECONDS if MODEL_PROVIDER.get(model) == "nvidia" else FIRST_WAIT_SECONDS
                    self.sleep(max(first * 2 ** (attempts - 1), error.retry_after or 0.0))
            if not reply.text.strip() and not reply.tool_calls:
                raise EmptyReply(f"{model} returned no text and no tool call")
            cost = cost_usd(model, reply.input_tokens, reply.output_tokens)
            latency_ms = (time.perf_counter() - asked) * 1000
        except Exception as error:
            # Any failure (429/503/504 after the last try, auth, timeout, empty reply, budget) still gets a row.
            self._log(model, trial, 0, 0, start, cost=0.0, cached=False, attempts=attempts, error=repr(error))
            raise

        if use_cache:
            with self._db() as db:
                db.execute(
                    "INSERT OR REPLACE INTO llm_cache (key, model, text, input_tokens, output_tokens, tool_calls,"
                    " latency_ms) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        key,
                        model,
                        reply.text,
                        reply.input_tokens,
                        reply.output_tokens,
                        json.dumps([call.model_dump() for call in reply.tool_calls]),
                        latency_ms,
                    ),
                )
        self._log(model, trial, reply.input_tokens, reply.output_tokens, start, cost, cached=False, attempts=attempts)
        return Completion(
            text=reply.text,
            tool_calls=reply.tool_calls,
            model=model,
            input_tokens=reply.input_tokens,
            output_tokens=reply.output_tokens,
            cached=False,
            retries=retries,
            latency_ms=latency_ms,
        )

    def _check_budget(self, model: str) -> None:
        """Before a paid call: refuse it once the spend logged since LLM_BUDGET_SINCE (UTC) reaches LLM_BUDGET_USD.
        The default budget is $0, so with no settings every paid call is refused and free calls pass."""
        if cost_usd(model, 1_000_000, 1_000_000) == 0:
            return
        budget = float(os.environ.get("LLM_BUDGET_USD") or 0)
        with self._db() as db:
            spent = db.execute(
                "SELECT COALESCE(SUM(cost_usd), 0) FROM llm_calls WHERE created_at >= ?",
                (os.environ.get("LLM_BUDGET_SINCE", ""),),
            ).fetchone()[0]
        if spent >= budget:
            raise BudgetSpent(f"budget spent: ${spent:.2f} logged, the limit is ${budget:.2f}")

    def _pace(self, model: str, tokens: int) -> None:
        """Waits until one more request of about `tokens` fits the model's per-minute limits."""
        if model not in RATE_LIMITS:
            return
        max_requests, max_tokens = RATE_LIMITS[model]
        now = self.clock()
        sent = [call for call in self.sent.get(model, []) if call[0] > now - 60]
        wait = 0.0
        # Drop the oldest calls until this one fits; it may go once the last dropped is a minute old.
        while sent and (len(sent) >= max_requests or sum(n for _, n in sent) + tokens > max_tokens):
            oldest, _ = sent.pop(0)
            wait = oldest + 60 - now
        self.sent[model] = sent
        if wait > 0:
            self.sleep(wait)

    def _log(
        self,
        model: str,
        trial: int,
        input_tokens: int,
        output_tokens: int,
        start: float,
        cost: float,
        cached: bool,
        attempts: int,
        error: str | None = None,
    ) -> None:
        # Latency is what the caller waited, so it includes any backoff sleeps.
        latency_ms = (time.perf_counter() - start) * 1000
        with self._db() as db:
            db.execute(
                "INSERT INTO llm_calls (model, trial, input_tokens, output_tokens, latency_ms, cost_usd,"
                " cached, attempts, error) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (model, trial, input_tokens, output_tokens, latency_ms, cost, cached, attempts, error),
            )

    def call_log(self) -> list[CallLogRow]:
        """Every logged call, oldest first."""
        with self._db() as db:
            rows = db.execute(
                "SELECT created_at, model, trial, input_tokens, output_tokens, latency_ms, cost_usd,"
                " cached, attempts, error FROM llm_calls ORDER BY id"
            ).fetchall()
        return [
            CallLogRow(
                created_at=r[0],
                model=r[1],
                trial=r[2],
                input_tokens=r[3],
                output_tokens=r[4],
                latency_ms=r[5],
                cost_usd=r[6],
                cached=bool(r[7]),
                attempts=r[8],
                error=r[9],
            )
            for r in rows
        ]


def estimate_tokens(messages: Messages, tools: Tools | None = None) -> int:
    # shortcut: characters / 3 is close, not exact (Groq counted up to a third more on Insider);
    # use a tokenizer if the call log shows a 413. The JSON text counts tool calls and tool schemas too.
    return len(json.dumps(messages) + json.dumps(tools)) // 3


def retry_after(message: str) -> float | None:
    """The wait a 429's text asks for, in seconds, or None if it names none."""
    found = RETRY_IN.search(message)
    if found is None or not any(found.groups()):
        return None
    minutes, number, unit = found.groups()
    seconds = float(number or 0) / (1000 if unit == "ms" else 1)
    return int(minutes or 0) * 60 + seconds


def cache_key(
    model: str,
    messages: Messages,
    temperature: float,
    max_tokens: int | None,
    trial: int = 0,
    tools: Tools | None = None,
) -> str:
    """Same request and trial in, same key out. sort_keys makes the JSON text stable."""
    request: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "trial": trial,
        "tools": tools,
    }
    return hashlib.sha256(json.dumps(request, sort_keys=True).encode("utf-8")).hexdigest()


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    input_price, output_price = PRICES_USD_PER_MILLION[model]
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000


class OpenAICompatibleProvider:
    """The real provider: picks NVIDIA NIM, Gemini or Groq by model name and calls it."""

    def __init__(self) -> None:
        load_dotenv(override=True)  # .env wins over stale shell variables
        self.clients: dict[str, openai.OpenAI] = {}

    def _client(self, provider: str) -> openai.OpenAI:
        if provider not in self.clients:
            base_url, key_name = PROVIDERS[provider]
            # max_retries=0: the gateway does the retrying, so every wait is ours and logged.
            self.clients[provider] = openai.OpenAI(api_key=os.environ[key_name], base_url=base_url, max_retries=0)
        return self.clients[provider]

    def __call__(
        self, model: str, messages: Messages, temperature: float, max_tokens: int | None, tools: Tools | None
    ) -> ProviderReply:
        client = self._client(MODEL_PROVIDER[model])
        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,  # type: ignore[arg-type]
                temperature=temperature,
                max_tokens=max_tokens,
                tools=tools or openai.omit,  # type: ignore[arg-type]  # omit: some providers reject "tools": null.
            )
        except openai.RateLimitError as error:
            wait = retry_after(str(error))
            # A per-minute limit never asks for more than a minute; a longer wait is a daily quota.
            if PER_DAY.search(str(error)) or (wait is not None and wait > 60):
                raise DailyQuotaUsed(str(error)) from error
            raise RateLimited(str(error), wait) from error
        except openai.InternalServerError as error:
            # 504: NIM's gateway timed out, as busy as a 503 (#5: it silently ended conversation 15.2 as an error).
            if error.status_code not in (503, 504):
                raise  # Other 5xx errors may be real bugs; retrying would only hide them.
            raise Overloaded(str(error)) from error
        usage = response.usage
        message = response.choices[0].message
        return ProviderReply(
            text=message.content or "",
            tool_calls=[
                ToolCall(
                    id=call.id,
                    name=call.function.name,
                    arguments=call.function.arguments,
                    extra_content=(call.model_extra or {}).get("extra_content"),
                )
                for call in message.tool_calls or []
                if call.type == "function"
            ],
            input_tokens=usage.prompt_tokens if usage else 0,
            output_tokens=usage.completion_tokens if usage else 0,
        )


def paused(error: DailyQuotaUsed | RateLimited) -> str:
    """What a run prints when it stops on a quota: why, and how to go on."""
    why = (
        "a daily quota is used up"
        if isinstance(error, DailyQuotaUsed)
        else f"still rate-limited after {MAX_ATTEMPTS} tries"
    )
    return (
        f"Paused: {why}.\n{error}\nEvery finished task is saved. Run the same command again (for a daily"
        " quota, once it frees up): the done part replays from the cache at no cost and the run continues."
    )


_default_gateway: Gateway | None = None


def complete(
    model: str,
    messages: Messages,
    temperature: float = 0.0,
    max_tokens: int | None = None,
    trial: int = 0,
    tools: Tools | None = None,
) -> Completion:
    """The one function the rest of Gatekeeper calls. Each call is a model-call span, cached calls too, so a free
    replay from the cache still gives a full trace."""
    global _default_gateway
    if _default_gateway is None:
        _default_gateway = Gateway(DEFAULT_DB_PATH, OpenAICompatibleProvider())
    attributes: dict[str, AttributeValue] = {
        SpanAttributes.OPENINFERENCE_SPAN_KIND: OpenInferenceSpanKindValues.LLM.value,
        SpanAttributes.LLM_MODEL_NAME: model,
        SpanAttributes.INPUT_VALUE: json.dumps(messages),
        SpanAttributes.INPUT_MIME_TYPE: OpenInferenceMimeTypeValues.JSON.value,
        "gatekeeper.trial": trial,
    }
    with tracer.start_as_current_span(model, attributes=attributes) as span:
        completion = _default_gateway.complete(model, messages, temperature, max_tokens, trial, tools=tools)
        span.set_attributes(
            {
                SpanAttributes.OUTPUT_VALUE: completion.model_dump_json(include={"text", "tool_calls"}),
                SpanAttributes.OUTPUT_MIME_TYPE: OpenInferenceMimeTypeValues.JSON.value,
                SpanAttributes.LLM_TOKEN_COUNT_PROMPT: completion.input_tokens,
                SpanAttributes.LLM_TOKEN_COUNT_COMPLETION: completion.output_tokens,
                SpanAttributes.LLM_COST_TOTAL: 0.0
                if completion.cached
                else cost_usd(model, completion.input_tokens, completion.output_tokens),
                "gatekeeper.cached": completion.cached,
                "gatekeeper.retries": completion.retries,
            }
        )
        return completion
