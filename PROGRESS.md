# Progress

## Chunk: next = Ticket #6 final run + Supabase (not started)
- #5 DONE and merged (PR #15, 15 Dec), issue closed. Policy check on bag updates (G19): 10/15 -> 11/15 on the same
  practice conversations, only 17.2 changed. Tracing choices G20; substring communicate scoring G18.
- Carry into #6: "no human" now = every action that passes the policy check runs; records have `blocked`, a block
  counts like a denial. Scores are substring-scored (say so in the README). Phoenix only needed with `--trace`.

## Next step
1. Plan learn/plans/slice-05.md written and shown (15 Dec): 4 setups, k=3, bootstrap-over-tasks CI, self-resume
   on NIM 503 (10 min wait), psycopg upsert to `setup_results`, RLS anon SELECT only. Waiting for his ok or
   changes (open: k=3 vs 4; 4 setups vs 3). Then branch `ticket-6-final-run` from main and build.

## Laptop power (15 Dec, his request)
- Sleep on AC set to Never for long runs (was 10 min). When the project ships, restore:
  `powercfg /change standby-timeout-ac 10`.
- Laptop ran low on memory once during a run (15 Dec); Phoenix server adds memory: keep other apps closed.

## Read on resume
- PROGRESS.md, learn/plans/slice-05.md, learn/DECISIONS.md G14 + G17-G20, src/gatekeeper/eval.py + metrics.py, issue #6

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
