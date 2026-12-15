# Progress

## Chunk: Ticket #5 trace review + fix (15 Dec 2026), BUILD stage
- Plan approved (he ran /implement #5). Q1 = yes (6 more train tasks), Q2 = yes (correct-actions-denied metric).
- DONE, committed on branch ticket-5-trace-review: 00154d4 tracing (`--trace`, tracing.py, LLM span in llm.complete,
  approval + tool spans in agent.py, session per conversation), `<run>.conversations.jsonl`, metric
  `correct_actions_denied`; 579485d NIM 504 retried like 503. 30 tests pass.
- Carry-in (a) SOLVED: in the first review-all run, 15.2 hit a NIM 504 after 10 calls (llm_calls id 2100); the gateway
  only retried 503, so the conversation ended as an error; the re-run replayed 10 and made 16 fresh. Replays today
  made 0 calls: `no-human-practice-traced` (pass^1 0.556, 117 LLM spans = 117 model calls, 9 sessions) and
  `review-all-practice-traced` (0.778, 13 GUARDRAIL spans = 13 reviews).
- RUNNING (background, resume loop, log in session scratchpad `wider.log`): `uv run python -m gatekeeper.eval --run
  no-human-wider --setup "no human" --split train --tasks 0 1 3 4 5 7 -k 1 --trace`. If the session was cleared:
  check data/runs/no-human-wider.jsonl exists; if not, re-run that command (cache replays the done part).
- Phoenix: `uvx --from arize-phoenix phoenix serve` (http://localhost:6006); projects = run names.

## Next step
1. When no-human-wider is done: taxonomy from 15 conversations (9 in no-human-practice-traced + 6), via a sub-agent
   reading data/runs/*.conversations.jsonl -> NOTES (type, count, example trace = session id).
2. SHOW HIM the taxonomy + proposed fix, wait for ok.
3. Fix, after-run (same 15 conversations' tasks/k, no human), numbers to NOTES + DECISIONS G18, GLOSSARY (session,
   span, trace, correct action denied), ARCHITECTURE. Code review (mattpocock-skills:code-review), PR, merge, close #5.

## Laptop power (15 Dec, his request)
- Sleep on AC set to Never for long runs (was 10 min). When the project ships, restore:
  `powercfg /change standby-timeout-ac 10`.
- Laptop ran low on memory once during a run (15 Dec); Phoenix server adds memory: keep other apps closed.

## Read on resume
- PROGRESS.md, learn/plans/slice-04.md, learn/DECISIONS.md G17, src/gatekeeper/agent.py, src/gatekeeper/eval.py

## Done tickets (details in NOTES, DECISIONS, git log)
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
