# Progress

## Chunk: Ticket #6 final run + Supabase (built, reviewed, merged; run not started)
- Built 15 Dec (commits d331694, 9d9ff47): `uv run python -m gatekeeper.final` (4 setups, k=3, test seal, bootstrap
  CI, 10-min busy wait, upsert to Supabase `setup_results`). Time per conversation now = model time with each call's
  first latency kept in the cache (G21). Supabase table created and checked: anon GET 200, POST/DELETE 401; empty.
- Seal checked: no test task in any earlier data/runs file.
- Reviewed (15 Dec, standards + spec): fixed infra-error conversations being saved as failures (now retried),
  added a 20 x k=3 completeness check before publish, latency now excludes pacing/backoff, SQL-vs-model test.
  41 tests pass. Merged to main.

## Next step
0. RUNNING unattended since 15 Dec 20:47 via `scripts/run_final.ps1` (hidden; survives a session clear, not a
   reboot). It restarts itself 1 h after a daily-quota stop (exit 3) and shows a Windows notification when it
   finishes or fails. State: `data/cache/final-status.txt`; progress `data/cache/final.log`, errors `final.err.log`.
   On resume: read final-status.txt. "running"/"daily quota used": nothing to do. "stopped": read final.err.log.
   Restart if needed: `Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy',
   'Bypass','-File','scriptsun_final.ps1'` (finished setups and cached calls are kept).
2. After it finishes: real numbers into NOTES.md (with the command), close #6, then #9.

## Laptop power (15 Dec, his request)
- Sleep on AC set to Never for long runs (was 10 min). When the project ships, restore:
  `powercfg /change standby-timeout-ac 10`.
- Lid close on AC set to "do nothing" (15 Dec, for the final run; was hidden/default sleep). Restore when shipped:
  `powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 1; powercfg /setactive SCHEME_CURRENT`.
- Phoenix stopped 15 Dec (the final run does not trace). Start it again only for `eval --trace`.
- Laptop ran low on memory once during a run (15 Dec); Phoenix server adds memory: keep other apps closed.

## Read on resume
- PROGRESS.md, learn/DECISIONS.md G21, src/gatekeeper/final.py, NOTES.md last section, issue #6

## Done tickets (details in NOTES, DECISIONS, git log)
- #5 trace review + fix (15 Dec, PR #15): taxonomy 5 failures in 15 (3 simulator); bag policy check 10/15 -> 11/15.
- #2 pilot gate (14 Dec, PR #12): agent = kimi-k3.1-pro on NIM (G14), 2 of 3 practice tasks; NIM backoff 15-120 s.
- #3 agent graph + eval, no human (14-15 Dec, PR #13): pass^1 0.556, pass^3 0 on train 12/15/17, k=3 (G15).
- #4 review setups (15 Dec, PR #14): review-all 0.778, no human 0.556, AI reviewer (Gemini) 0.444: approved both
  mistakes, denied a correct action (G17).
- G16 (15 Dec, D56): live backend (#7) and Live page dropped; #9 sets up the site, #10 deploys only the site.

## Ticket map
#5 Trace review + fix | #6 Final run + Supabase (#4,#5) | #9 Result pages | #10 Deploy, HUMAN | #11 Ship gate docs.
Per ticket: plan saved, build, review with `mattpocock-skills:code-review` (NOT the built-in one), docs updated
(D54: no quizzes during build).

## Workflow notes
- His workflow (Matt Pocock's): spec issue #1 -> tickets -> implement ticket by ticket. Claude implements, does not
  write spec or tickets unless asked. Eval runs: `uv run python -m gatekeeper.eval --run <name> --setup "<setup>"
  --split train --tasks ... -k N` (records never overwritten; a re-run replays the cache).
