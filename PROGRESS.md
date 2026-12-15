# Progress

## Chunk: Ticket #5 trace review + fix (15 Dec 2026), plan stage
- Plan `learn/plans/slice-04.md` WRITTEN and shown 15 Dec, WAITING for his `ok` + answers to Q1/Q2.
- Facts found: deps `arize-phoenix-otel` + `openinference-instrumentation-langchain` already in pyproject. Train split
  = 30 tasks (data/tau2/domains/airline/split_tasks.json); next 6 in split order not yet used: 0, 1, 3, 4, 5, 7.
  No-human practice failures so far: 12.2, 15.2, 17.0, 17.2 (4 of 9).

## Open questions for him (asked 15 Dec), word for word, with recommendations
- **Q1.** "Widen the practice set with the next 6 train tasks at k=1 (~2-3 h, Rs 0)?" Rec: yes; 4 failures cannot
  rank failure types.
- **Q2.** "Add a metric 'correct actions denied' (reviewer denied an action the ideal reviewer would approve)?" Rec:
  yes, in this ticket (pure function + one test), so #6 reports it. (Carry-in (b) from #4.)

## Next step (after `ok`)
1. Build: `--trace` flag in eval (phoenix.otel.register + LangChain instrumentor, flush at end), LLM span in
   `llm.complete` (model, tokens, cached, cost), GUARDRAIL span per review, TOOL spans from tool results on the
   next turn (shortcut: no real duration), session id = task + seed; save tau2's full results next to the records.
   Tests: span tree with in-memory exporter; cached call still makes an LLM span.
2. Replay #4 runs with `--trace` under new run names (free). Diagnose carry-in (a): review-all re-run made 16 new
   calls in 15.2 though the first run had finished it (check llm_calls table for those calls' keys).
3. Run the 6 new train tasks (no human, k=1, background, log in session scratchpad).
4. Taxonomy (type, count, example trace) -> NOTES; SHOW HIM the taxonomy + proposed fix before building it.
5. Fix, after-run on the same tasks/k, numbers to NOTES + DECISIONS (G18), GLOSSARY, ARCHITECTURE. Code review
   (mattpocock-skills:code-review), PR, merge, close #5 (memory: allowed). Ticket report per CODING_STANDARDS O.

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
