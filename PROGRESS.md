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
- Docs done so far: ARCHITECTURE (tracing.py, Phoenix), GLOSSARY (span, trace, session, OpenTelemetry/OpenInference,
  correct action denied, failure taxonomy), commit 1f561fa. DECISIONS G18 = substring communicate scoring (written); the fix's decision will be G19.
- Sub-agent was reading the 4 failures of the first 9 (12.2, 15.2, 17.0, 17.2) and saving its report to
  `data/cache/taxonomy-first-9.md` (gitignored). If that file is missing, re-run that reading with a sub-agent on
  `data/runs/no-human-practice-traced.conversations.jsonl` (failures: reward < 1; first wrong message, failure type,
  proposed fix).
- ~18:35 Claude Code KILLED the run + Phoenix (system low on memory). Reached: tasks 0, 1, 4 passed (reward 1);
  task 5 was running (not saved); 7 not started. Do not restart without his ok (free memory 4.5 of 15.2 GB after).
- Task 3 ERRORS for a scoring reason: attempt 1 = NIM 503 queue + nemotron empty reply; attempt 2 (18:07) finished
  the conversation, then tau2's COMMUNICATE scorer called its default SEMANTIC judge (an OpenAI model via litellm)
  -> 401 invalid key. Train tasks with communicate_info: 3 ['4'], 7 ['1628'], 11, 14, 23 (all numbers); 12/15/17/0/1
  have none, so past scores are unaffected. ANSWERED (his yes, 18:45): eval.py now sets `communicate_scoring=
  CommunicateScoring(scorer=SUBSTRING)` (G18, not committed yet). 30 tests pass.
- DONE 19:45: no-human-wider pass^1 0.833 (5 of 6; 0,1,3,4,5 pass, 7 fails), records + conversations saved.
  Taxonomy DONE -> NOTES.md 'Failure taxonomy, practice set' (5 failures: 3 simulator, 1 baggage allowance 17.2,
  1 transfer 12.2). Shown to him 19:55 with the fix proposal; WAITING for his ok (see Next step 2).
- (was) RESTARTED ~18:50 with --trace, Phoenix up (new session; log:
  `C:/Users/rambs/AppData/Local/Temp/claude/C--Gatekeeper/9c8e321a-ce68-440a-bbe4-99dc37905a2f/scratchpad/wider.log`,
  resume loop up to 6 attempts, 5 min apart). Old log of the killed run:
  `C:/Users/rambs/AppData/Local/Temp/claude/C--Gatekeeper/1e6fed6c-fdfb-4429-899a-880b3ddde805/scratchpad/wider.log`): `uv run python -m gatekeeper.eval --run
  no-human-wider --setup "no human" --split train --tasks 0 1 3 4 5 7 -k 1 --trace`. If the session was cleared:
  check data/runs/no-human-wider.jsonl exists; if not, re-run that command (cache replays the done part).
- Phoenix: `uvx --from arize-phoenix phoenix serve` (http://localhost:6006); projects = run names.

- 15 Dec (after clear): he said OK to the fix. BUILT + committed d4de10e: `baggage_error`/`checked` in agent.py
  (FREE_BAGS table; reads latest reservation + user tool results; blocks in every setup before review; GUARDRAIL span
  "policy check"; shortcut: passes unchecked if records not read yet). Verified formula on all 5 gold baggage actions
  in tasks.json (12,17,21,22,33) using cabin after gold flight changes. 31 tests pass. b17b815 = wider run records.
- AFTER-RUN started in background (log: scratchpad of session 5f5222cf.../fix.log): runs `no-human-practice-fix`
  (12 15 17 k=3) then `no-human-wider-fix` (0 1 3 4 5 7 k=1), --trace. Cache replays every conversation where the
  check never fires, so only changed conversations cost calls. If cleared: check data/runs/*-fix.jsonl; re-run same
  commands if missing (cache replays done part).

- AFTER-RUN DONE: 10/15 -> 11/15 (practice 0.556 -> 0.667, wider 0.833 -> 0.833); only 17.2 flipped; 5 new calls.
  Docs done: NOTES 'Fix: policy check...', DECISIONS G19, GLOSSARY policy check, ARCHITECTURE. Committed.
  Code review DONE; fixed: blocked actions kept in records + counted as denials (metrics), malformed args pass to
  tau2, guardrail span helper, rename policy_error, G18->G5 refs, session ids in NOTES, G20 tracing. -fix records
  rebuilt from cache. Remaining: PR, merge, close #5. Skipped: llm.py cost recomputed in span (minor).

## Next step
0. Phoenix must be running for traced runs: check `curl http://localhost:6006`; if down, start it in background.
1. When no-human-wider is done (data/runs/no-human-wider.jsonl exists): sub-agent reads its failures in
   no-human-wider.conversations.jsonl the same way; merge with taxonomy-first-9.md -> NOTES (type, count, example
   trace = session id `task <id> seed <seed>`).
2. APPROVED (his ok after clear) and built. Was: SHOWN (19:55). Proposed fix: code computes free bags from PROFILE membership x cabin x passengers (policy table)
   and the graph rejects update_reservation_baggages whose nonfree != max(0, total - free), telling the agent why.
   Caveat told to him: only 1 of 15 failures is this type, so before/after on the 15 can move at most ~1 conv.
   Rec measurement: the 15 (plan) + task 17 k=3 again. Wait for his ok / choice.
3. Fix, after-run (same 15 conversations' tasks/k, no human), numbers to NOTES + DECISIONS G19, GLOSSARY (session,
   span, trace, correct action denied), ARCHITECTURE. Code review (mattpocock-skills:code-review), PR, merge, close #5.

## Laptop power (15 Dec, his request)
- Sleep on AC set to Never for long runs (was 10 min). When the project ships, restore:
  `powercfg /change standby-timeout-ac 10`.
- Laptop ran low on memory once during a run (15 Dec); Phoenix server adds memory: keep other apps closed.

## Read on resume
- PROGRESS.md, learn/plans/slice-04.md, learn/DECISIONS.md G17, data/cache/taxonomy-first-9.md, src/gatekeeper/agent.py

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
