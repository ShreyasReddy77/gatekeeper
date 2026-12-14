# Notes

Running log: what was tried, what worked, what did not.

## 14 Dec 2026 - Setup

- Folder, `uv` project (`gatekeeper` under `src/`), Python 3.12. All requested packages installed with
  `uv sync`; none dropped.
- tau2-bench pinned to commit d922290 (7 Dec 2026). It needs Python >=3.12,<3.14. Installed from git it
  ships no data, so the airline data (db.json, policy.md, tasks.json, split_tasks.json, MIT) plus tau2's small
  benchmarks/judge_catalog/task_subsets folders were copied to `data/tau2/` (7.3 MB); `gatekeeper/__init__.py`
  sets `TAU2_DATA_DIR`. Run outputs go to `data/simulations/` (ignored).
- tau2 airline: 50 tasks, 14 tools, 43 tasks with gold actions. Its official split is **train 30 / test 20**,
  not the ~20 practice / 30 test written in D51. Open question for him.
- `llm.py` adapted from Insider: Cerebras/Gemini/Groq, trial number in the cache key, $0 budget cap by default.
  Dropped for now: native tool calls and the JSON-in-reasoning rescue (Insider-specific; the pilot slice decides
  how the agent calls tools). 5 tests pass.
- Phoenix: `uv run phoenix serve` does not work, because `arize-phoenix-otel` is only the client. The server
  runs with `uvx --from arize-phoenix phoenix serve` (23.0.0, up on :6006 in ~10 s once downloaded).
- `.env`: Groq key NOT copied: `C:\Insider` no longer exists on disk (it was there at the start of setup).
  All keys still to be pasted by him.

## 14 Dec 2026: Cerebras needs a card -> dropped

Checked no-card options (14 Dec): GitHub Models retired (30 Jul 2026); Mistral free tier gone (402);
HF no free credits; Together $5 minimum; SambaNova needs a card. Left: Gemini Flash-Lite free on a new
AI Studio project (~500 RPD), NVIDIA NIM build.nvidia.com (40 RPM, daily cap unverified, phone check,
+91 numbers sometimes fail), Gemma 4 on AI Studio (~1,500 RPD unverified; Insider found Gemma 4 26B
~31 s/call), Groq (~40 tau2-size calls/day: checks only), OpenRouter free (50 RPD).
Plan: agent on Flash-Lite, customer simulator on NIM (or Gemma) so the two roles use separate quotas;
the same simulator for every review setup keeps the comparison fair. Pilot measures calls per conversation;
if quota is short, cut k to 3 before cutting a setup.

## 14 Dec 2026: all keys in, check passes (5 OK)
- llm.py/check.py: Cerebras swapped for NVIDIA NIM (`integrate.api.nvidia.com/v1`).
- Supabase first FAILED: the DB password contains `@`, so libpq read the host as `1@aws-1-...`. Fixed by
  percent-encoding the password in `.env` (`@` -> `%40`). Postgres 17.12.
- Supabase region is `ap-northeast-1` (Tokyo), not Mumbai as planned. Fine for the eval (runs locally);
  adds latency for the live app. Not worth recreating unless the live demo feels slow.
- NIM nemotron answered "ready" with 140 output tokens: probably thinks before answering. The pilot measures it.

## 14 Dec 2026: pilot gate (ticket #2), five runs
- Run 1: every task infrastructure_error. NIM 400 "tool_calls: Value is not nullable": tau2 sends `null` keys and a
  top-level tool-call `name`. Fixed in `bridge.provider_messages`. Gemini 400 "Invalid Auth key": old key expired;
  he made a new one.
- tau2 needs its English language pack: copied `data/tau2/multilingual/en/` from the uv git cache (MIT).
- Run 3: Gemini 400 "Function call is missing a thought_signature". Gemini 3 attaches a signature to each tool call
  and needs it back. Fixed: `llm.ToolCall.extra_content`, re-attached by call id in the bridge.
- Run 3: Groq 413 "Request too large ... TPM Limit 8000, Requested 8236". One airline request is bigger than
  Groq's whole per-minute limit: no pacing fixes that, Groq cannot be the agent.
- Run 3 crashed in the report: tau2's ToolMessage has no `raw_data`. Fixed.
- Run 4: Gemini still 400. Its first tool-call reply had been cached in run 3 BEFORE the fix, without the
  signature, and the cache kept replaying it. Deleted those 3 rows. Lesson: a cache that stores a lossy reply
  replays the loss forever; when the stored shape changes, drop the rows made before it.
- Run 5 (the result): Gemini 95% reliable tool calls but 0 of 3 tasks solved (task 12 transferred to a human
  instead of upgrading; 15 booked the wrong flights; 17 only read, never wrote). Needs 4.1 days of quota for
  the smallest plan: NO GO under the 2-day rule. He chose a multi-day run (G14).
- A cached replay of the Gemini tasks made 0 provider calls.
- Groq's real free limits for gpt-oss-120b are 10 req/min and **100 req/day** (console.groq.com/docs/rate-limits,
  fetched 14 Dec), not the 30 / 1,000 remembered from Insider. Fixed in llm.py, pilot.py and MODELS.md.
- Run 6 (14 Dec, after the code review; command `uv run python -m gatekeeper.pilot`): the cache replayed every done
  call; Groq task 15's request that got 413 in run 3 went through this time (Groq says cached tokens do not count
  toward its limits, a likely reason) and the task finished: **score 1**. Groq now 1 of 3 solved, 95% reliable.
  Gemini unchanged (0 of 3, 95%, 4.08 days for k=3, 3 setups). At 100 req/day, Groq as the agent needs 49 days:
  not a real option. The printed "Agent model: gpt-oss-120b" comes from `choose_agent` ranking score before days.
- Tool-call reliability counts a tool's own refusal ("reservation not found") as a failure too, so 95% is a lower
  bound on valid calls, not the exact share.
