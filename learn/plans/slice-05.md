# Slice 05 - Final measured run on the test tasks, results to Supabase (ticket #6)

**What it builds.** One command, `uv run python -m gatekeeper.final`, that (1) refuses to start if any earlier
records file holds a test task, (2) runs the 20 test tasks x k=3 under each of the 4 setups through `eval.py`'s
existing `run_trials` / `trial_record`, one records file per setup (`final-<setup>.jsonl`, never overwritten),
(3) computes the metrics plus a 95% CI for pass^1 and pass^3, and (4) writes one row per setup to a Supabase
table the website reads with the public key.

**Why.** It is the headline number. Everything before it was practice on train tasks; #9's pages show only this.

```mermaid
flowchart LR
  G[guard: no test task in earlier records] --> R[run setups in cache order<br/>no human, money, review-all, AI]
  R -->|NIM busy: wait 10 min, resume from cache| R
  R --> F[data/runs/final-*.jsonl]
  F --> M[metrics + bootstrap CI]
  M --> S[(Supabase setup_results<br/>RLS: anon may only SELECT)]
  S --> W[website, #9]
```

**Cost.** Wall time, not money. No human runs fresh (60 conversations, ~10-17 min each on NIM, ~10-17 h). The
other setups replay that cache and only pay from the first point they differ (practice: money 0 new calls,
review-all 18, AI 21 for 9 conversations), so all 4 setups take about 1-2 days of unattended running. Gemini
reviewer: ~150 calls of its 500/day.

| Decision | Option | Good | Bad | Chosen? |
|---|---|---|---|---|
| Setups | All 4 (G17) | review-all is the safe end of the chart; cheap thanks to the cache | ~20% more wall time than 3 | **yes** |
| | 3 (G14's no human / money / AI) | a bit faster | chart loses its "human approves everything" end | |
| k | 3 (G14) | ~1-2 days; same k as practice | headline is pass^3, not the spec's pass^4 | **yes** |
| | 4 | the spec's pass^4 | ~+33% wall time (~+5-8 h) against the 24 Dec target | |
| 95% CI | Bootstrap over tasks (resample the 20 tasks, 10,000 times, fixed seed) | the 3 trials of one task are not independent; this respects that; works for pass^3 too | a few lines of code to explain | **yes** |
| | Wilson interval on 60 conversations | one formula | treats 60 conversations as independent: too narrow; no pass^3 | |
| Busy NIM (503) | Command waits 10 min and resumes itself; a real daily quota still stops | runs overnight unattended | a long outage loops (prints each wait) | **yes** |
| | Stop; re-run by hand (as now) | no new code | someone must watch for 1-2 days | |
| Supabase writes | `psycopg` with `SUPABASE_DB_URL` (already used by `check.py`); table SQL in `sql/results.sql`, run by the command | no new dependency; upsert per setup = re-run is safe | the table owner bypasses RLS (fine: only this local script has it) | **yes** |
| | supabase-py with the service key | REST like the site | new dependency for 4 rows | |
| What goes up | One row per setup: run count, every metric, CI bounds | what Home and Results need | trace replay data waits for #9 | **yes** |
| | Also every trial record | lets the site drill down | nothing in #9 needs it yet | |

**RLS.** `enable row level security` + one policy `for select to anon using (true)`; no insert/update/delete
policy, so the public key can read and nothing else. Checked once by hand: a REST GET with the anon key works, a
POST is refused.

**Tests.** The guard (a train-only records dir passes, a test task in it stops the run) and the CI (all tasks
pass -> [1, 1]; bounds contain the point value). No test touches Supabase or a model.

**What the framework hides.** Nothing new: tau2 still runs and scores; Postgres RLS is the only new idea.
