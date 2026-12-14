# Slice 01 - Pilot gate (#2)

**What:** one command, `uv run python -m gatekeeper.pilot`, runs 3 practice tasks per agent candidate (Gemini
3.5 Flash-Lite, Groq gpt-oss-120b) through tau2's own runner and scorer, with NIM nemotron as the customer
simulator. It prints a per-task report, tool-call reliability, a projection of the full eval against each
provider's daily quota, and **go** or the cut.
**Why:** G3. Measure what one task costs before building around it (the Insider lesson).

```mermaid
flowchart LR
    CMD["pilot.py"] --> RUN["tau2 run_tasks<br/>(train tasks 12, 15, 17)"]
    RUN --> AG["GatewayAgent<br/>(tau2 LLMAgent subclass)"]
    RUN --> US["GatewayUser<br/>(tau2 UserSimulator subclass)"]
    AG -->|messages + 14 tools| GW["Gateway.complete"]
    US -->|messages| GW
    GW --> P["Gemini / Groq / NIM"]
    RUN -->|reward, messages, usage| REP["report: per task, reliability,<br/>projection, go / cut"]
```

**What tau2 hides:** the conversation loop, the airline database and tools, and the scorer. We replace only the
one method that asks a model for the next message (`_generate_next_message`), via tau2's own registry.

| Choice | Option | Good | Bad | Chosen? |
|---|---|---|---|---|
| Hook into tau2 | Subclass `LLMAgent` / `UserSimulator`, register them | Supported API; tau2 keeps loop and scorer (E2) | Tied to tau2's class names | **Yes** |
| | Monkeypatch `generate` | Tiny | Imported by name in 5+ modules; fragile | No |
| How the agent calls tools | Provider-native tool calls (OpenAI `tools`) | All 3 providers speak it; tau2 already builds the schemas | Each provider's quirks show up here | **Yes** (the pilot measures if it holds) |
| | Structured text (JSON in the reply) | Works with any model | Our own parser and prompt; more ways to fail | Fallback only if native fails |
| Malformed tool call (bad JSON) | Pass it to tau2's environment, which answers "Error" and the agent sees it | Counts as a failed tool call; the conversation goes on | none | **Yes** |
| | Raise | | tau2 silently retries the whole conversation, burning quota | No |
| Which 3 tasks | First 3 practice tasks with a write action and no "communicate" fact: **12, 15, 17** | Writes are what review setups gate; no LLM judge (it would call gpt-5.5 outside our gateway) | Not a random sample | **Yes** |
| Daily quota stop | Agent turns `DailyQuotaUsed` into a tau2 `NonRetryableError` | tau2 stops the whole run instead of retrying; re-run replays from cache | One small wrapper | **Yes** |
| Concurrency | 1 conversation at a time | Pacing stays simple; Groq's 8K tokens/min | Slower | **Yes** |

**Gateway change (the only edit to `llm.py`):** `complete(..., tools=None)`. The reply gains `tool_calls`, the
cache stores them (one new column, added to the existing table, no rows lost), the cache key includes the tools,
and a reply with tool calls but no text is not "empty". Retries (429/503) are reported back per call.

**Projection rule:** full eval = 20 test tasks x k x 4 setups, plus AI-reviewer calls (one per write action in
the AI-reviewer setup). Per provider: days = max(calls / requests-per-day, tokens / tokens-per-day). Go if every
provider fits in 2 days. Else k=4 -> 3; still over: drop setups in order (open question 1). AI reviewer model:
the candidate whose provider has the most quota left after the agent and the simulator.

**Done means (K2):**
- `test_tool_call_reply_is_returned_and_cached_with_its_tool_calls` (fake provider, no network)
- `test_daily_quota_stops_the_whole_tau2_run` (fake provider raises; `run_tasks` raises, no retry)
- `test_projection_goes_cuts_k_then_drops_a_setup` (hand-built numbers)
- `uv run python -m gatekeeper.pilot` prints the report; run twice, the second run makes 0 provider calls
- ruff, mypy, pytest pass; NOTES.md, MODELS.md, G14 written; you approve go / cut

**Open questions**
1. If k=3 is still over quota, which setup goes first? **Recommended:** "review every write action" (the
   headline compares no human vs money-only vs AI reviewer; no human is the baseline and never goes, E6).
2. A rough guess before measuring: Gemini's 500 requests/day x 2 days = 1,000 agent calls, but 20 x 4 x 4 = 320
   conversations x ~10 calls is ~3,200. It may not fit even after cuts. Setups share cached prefixes (same
   request = cache hit until the first review differs), which could save a lot. **Recommended:** project
   conservatively (no sharing), and print the shared-prefix saving separately as an upside, not counted in go.
