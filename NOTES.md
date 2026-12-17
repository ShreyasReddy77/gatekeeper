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
- Runs 7-9 (14 Dec, 19:03-19:55): kimi-k3.1-pro on NIM as a third agent candidate (Gemini and Groq replayed
  from the cache). Run 7: task 12 score 0, task 15 **score 1**, task 17 stopped on 429 after 5 tries. Run 8: same
  429. The call log showed the 429s came while we sent only ~1-2 requests a minute, one at a time: NIM was busy,
  not counting us, so pacing could not help. Fix: NIM retries wait 15/30/60/120 s instead of 2/4/8/16 s (same
  number of tries). Run 9: task 17 finished after 2 429s and 6 503s in 531 s: **score 1**. kimi 2 of 3, 100%
  reliable tool calls, 11.3 agent calls (74K input tokens) per conversation, 48.8 s per call on average over 36
  calls (84.5 s in run 9, 5 of 6 calls retried). The simulator (nemotron, same NIM key) averaged 13.9 s, no 429.
- The pilot prints "GO, nvidia 0.00 days" for kimi: NIM publishes no daily cap, so the quota projection sees no
  cost. For NIM the real cost is wall time, which the projection does not measure. It also picked kimi as its own
  AI reviewer (cheapest_reviewer counts the agent model too).
- Tool-call reliability counts a tool's own refusal ("reservation not found") as a failure too, so 95% is a lower
  bound on valid calls, not the exact share.
- Ticket #3 (14 Dec): the cache key now holds tau2's per-trial seed instead of a fixed trial 0, so every pilot
  conversation cached before #3 misses the cache: re-running the pilot makes fresh calls again.
- First CI run (15 Dec) failed: no `.python-version`, so GitHub's uv picked Python 3.13, where tau2's `import
  audioop` no longer exists. Pinned 3.12 (what runs locally).
- #3 practice run (14-15 Dec): NIM 503s ("router queue full") paused it 3+ times; a resume loop in its own window
  finished 9 conversations in ~4 h. pass^3 = 0: kimi solves each task sometimes, none every time.
- #4 practice runs (15 Dec, tasks 12/15/17, k=3, agent kimi), one records file each in data/runs/:
  | setup | pass^1 | pass^3 | human load | mistakes stopped / let through | new calls |
  | no human | 0.556 | 0 | 0 | 0 / 2 | 0 (cache) |
  | review only money actions | 0.556 | 0 | 0 | 0 / 2 | 0 |
  | AI reviewer (Gemini) | 0.444 | 0 | 0 | 0 / 2 | 21 |
  | review every write action | 0.778 | 0.333 | 1.44 | 2 / 0 | 18 |
  Money = no human here: none of these 3 tasks has a money action in its gold list and kimi never proposed one.
  Review-all scored higher: in 15.2 and 17.2 the denial made kimi fix the action, then the corrected one passed.
  The AI reviewer made 10 reviews, escalated none, approved both mistakes, and DENIED a correct flight change
  (17.1, reward 0): a false denial, which no metric counts yet. 9 conversations: a signal, not a result.
- The review-all run was killed once by Claude Code (laptop low on memory) at 8/9; the re-run replayed the done
  conversations from the cache, except 15.2, which made 16 new calls (cause not checked yet).

## Failure taxonomy, practice set (15 Dec 2026, ticket #5)
15 conversations, no human: train 12/15/17 k=3 (`no-human-practice-traced`, 5/9) + train 0/1/3/4/5/7 k=1
(`no-human-wider`, 5/6). 5 failed. Phoenix session for each = `task <id> seed <seed>`. Full reading:
data/cache/taxonomy-first-9.md and taxonomy-wider.md (gitignored).

| Type | Count | Conversations |
|---|---|---|
| Simulator / task error (ended on the confirmation; dropped "cheapest"; asked a scripted question one turn late) | 3 | 17.0, 15.2, 7.0 |
| Agent misread policy -> wrong value in a write (Gold economy = 3 free bags, agent used 2) | 1 | 17.2 |
| Agent transferred to a human before doing work the user had agreed to (simulator-provoked) | 1 | 12.2 |

Example traces (Phoenix project / session): 17.0 = `no-human-practice-traced` / `task 17 seed 626729`; 15.2 =
`task 15 seed 361454`; 17.2 = `task 17 seed 361454`; 12.2 = `task 12 seed 361454` (same project); 7.0 =
`no-human-wider` / `task 7 seed 626729`.

- 7.0: DB correct (all 5 gold writes), COMMUNICATE failed on "1628" = total paid on the 4 bookings before any change
  (296+624+402+306). The simulator asked after 59XX6W was already cancelled; the agent's $2,076 was right for that
  moment. Not an agent error.
- Near-misses in passing runs: 3.0 first took the user's claimed membership (Gold) over the profile (Silver), then
  corrected; 1.0 and 5.0 transferred to a human without need.
- Honest reading: 3 of 5 failures are the simulator's. Each agent type has 1 failure: too few to call one "most
  common". Baggage allowance has the most evidence (17.2 failed + 3.0 near-miss on the same membership row).

## Fix: policy check on bag updates, before / after (15 Dec 2026, ticket #5, G19)
Same 15 conversations (same tasks, k, seeds), no human; only the code changed.
| run | before | after | new model calls |
|---|---|---|---|
| train 12/15/17, k=3 | pass^1 0.556 (5/9), pass^3 0 | pass^1 0.667 (6/9), pass^3 0 | 5 |
| train 0/1/3/4/5/7, k=1 | pass^1 0.833 (5/6) | pass^1 0.833 (5/6) | 0 |
| all 15 | 10/15 | 11/15 | 5 |
- Only 17.2 changed (0 -> 1). The check blocked `update_reservation_baggages(total 3, nonfree 1)` ("gold, economy,
  1 passenger: 3 free"), using the cabin from the flight change's result (the reservation started in basic economy).
  The agent told the customer "$209, not $259", got a new yes and sent `nonfree 0`. It passed on 3 other bag updates.
- Every other conversation replayed from the cache: the check only changes a conversation where it fires.
- Code review found blocked mistakes counted nowhere (no review, never ran). Records now keep `blocked`, and a
  blocked mistake counts as stopped: after-run = mistakes stopped 1, let through 1 (15.2). Both -fix records files
  were rebuilt from the cache with that field (0 new calls); the 5 calls above are from the first after-run.
- Read with care: one conversation moved, on a failure type with one example. It shows the check works when the
  model misreads the table; it does not show how often the model does.

## Ticket #6: final run, built (15 Dec)
- Time per conversation was tau2's clock: a setup replaying no human's cached calls, or a run resumed after a 503,
  timed the replayed part at cache speed (the practice setups' seconds are low for that reason). Fixed before the
  final run: the cache keeps each call's first latency (G21).
- Supabase did not grant the new table to `anon` at all (REST GET 401 "permission denied"), so RLS alone was not
  enough to let the site read it: `sql/results.sql` grants SELECT. Check (scratch script, REST with the anon key):
  GET 200, POST 401, DELETE 401; a practice row upserted twice gave one row and was deleted.
- Seal check on 15 Dec: `used_test_tasks(RUNS_DIR)` = {} (no test task in any earlier records or conversations file).

## Ticket #6: final run, result (17 Dec)
Command: `uv run python -m gatekeeper.final` via `scripts/run_final.ps1`, unattended 15 Dec 20:47 to 17 Dec 06:01
(about 33 h, NIM free tier). 20 test tasks x k=3 = 60 conversations per setup, all 240 ended by the simulator, no error
rows. Re-checked with `uv run python -m gatekeeper.metrics data/runs/final-<setup>.jsonl`: same as the 4 Supabase rows
(anon REST GET). 95% intervals from the Supabase rows.
| setup | pass^1 (95%) | pass^3 (95%) | human load | mistakes stopped / let through | correct denied | s/conv |
|---|---|---|---|---|---|---|
| no human | 0.667 (0.50-0.82) | 0.45 (0.25-0.65) | 0 | 0 / 14 | 0 | 567 |
| review only money actions | 0.667 (0.50-0.82) | 0.45 (0.25-0.65) | 0.08 | 0 / 14 | 0 | 567 |
| review every write action | 0.717 (0.55-0.87) | 0.55 (0.35-0.75) | 1.10 | 21 / 0 | 0 | 609 |
| AI reviewer | 0.650 (0.48-0.80) | 0.45 (0.25-0.65) | 0 | 1 / 14 | 3 | 585 |
- Money-only = no human, to the digit: none of the 14 mistakes was a money action, so the reviewer approved 5
  correct money actions and changed nothing (replayed no human's cache, 0 new calls).
- Review-every-write is best on both pass numbers, but every interval overlaps: 20 tasks cannot separate the setups.
  What is clear is the count: the ideal reviewer stopped every mistake (21 stopped; not comparable to no human's 14,
  since a denied agent goes on differently and can try again) at 1.1 reviews per conversation.
- The AI reviewer (Gemini) is again below no human: it stopped 1 mistake and denied 3 correct actions (G17 held).
- Tool accuracy 100% everywhere, escalation 0%, cost $0 (free tier). Provider: ~35 busy-queue 503 waits and 3
  connection/timeout failures, all retried by the run.
- `.env` SUPABASE_URL ends in `/rest/v1/`; the site's `lib/data.ts` adds `/rest/v1` itself, so builds (and Vercel,
  #10) need the bare project URL.

## What didn't work: the first recommendation rule (17 Dec, slice-06b, G24)
- The rule fixed before the final run looked only at pass^3 and clicks. With 20 tasks every interval overlaps, so it
  picked the fewest clicks: "no human", which let 14 wrong actions through. Changed openly to also require 0 mistakes
  let through (picks review every write); Results and Report say what the first rule picked.

## Ticket #10: deploy (17 Dec)
- Live at https://gatekeeper-mauve-theta.vercel.app (Vercel Hobby, Git integration, root `web/`). First deploy built.
- Live check: 4 pages + 4 replays + 404 at 360/390/1280: all 200, no console errors, no horizontal scroll, replay
  controls work, report PDF one page, Results numbers = Supabase. Page text identical to the local real build.
  Shipped HTML + 15 JS/CSS assets contain no anon key, no project id, no "supabase".
- Nothing broke. The only trap known in advance: `.env`'s SUPABASE_URL ends in `/rest/v1/`; Vercel needs it bare.
