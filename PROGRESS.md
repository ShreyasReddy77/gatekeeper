# Progress

## Chunk: Ticket #4 review setups (15 Dec 2026) DONE
- PR #14 merged 15 Dec, issue #4 closed, local main pulled. Results in NOTES (review-all pass^1 0.778 vs no human
  0.556; AI reviewer 0.444: approved both mistakes, denied a correct action). Ticket report given in chat.

## Next step
- Ticket #5 (trace review + fix): plan first, `learn/plans/slice-04.md`. Carry in from #4 (see section below):
  (a) why review-all re-run made 16 new calls in 15.2; (b) ask him whether to add a false-denial metric.
- When the project ships: restore laptop sleep (section below).

## Previous chunk: Chunk: Ticket #4 review setups (15 Dec 2026), branch `ticket-4-review-setups`
- Plan `learn/plans/slice-03.md` APPROVED (he ran /implement #4). Answers: Q1 drop interrupt + checkpointer; Q2 AI
  reviewer = Gemini 3.5 Flash-Lite; money tools = cancel_reservation + send_certificate (G6, NOT the plan's 5).
  All recorded in G17 (DECISIONS), including the 7 no-gold-tasks rule.
- BUILT + COMMITTED 3af0665 (ruff, format, mypy strict OK; pytest 25 passed): agent.py (WRITE_TOOLS from tau2,
  MONEY_TOOLS, needs_review, ModelCall, Review.by/.call, Reviewer(action, messages, trial) -> Review,
  IdealReviewer, AIReviewer via bridge.complete_or_pause, denial loop MAX_PROPOSALS=3 then GAVE_UP text, mistakes
  flagged in raw_data, denied exchange kept in agent state), eval.trial_record (agent_calls, reviewer tokens,
  mistakes), metrics (human_load, mistakes_stopped/let_through, escalation_rate), tests: 5 new agent-graph tests,
  2 metrics tests. Mutation-checked: gate + escalation tests fail when broken.
- Old data/runs/no-human-practice.jsonl no longer validates (new required fields): rebuild from cache, see step 2.

## Next step (in order)
1. DONE: code review since 82f8619, fixes committed 4d7e56c (26 passed): one mistake per wrong action (name+args)
   per conversation in metrics (G17 line added); shortcut comments got upgrade triggers; plan note. Kept as is:
   tool-call ids (kimi UUIDs, checked unique), duplicated ModelCall building, held-back mistakes (shortcut).
   For step 3: GLOSSARY 'Human load' must change to 'human decisions per conversation' (code counts by=human).
2. IN PROGRESS 15 Dec ~12:50: Gemini sanity check OK (denies a >24h basic cancel, approves a <24h one).
   no-human-practice-2 DONE: 0 calls, pass^1 0.556, pass^3 0, 100% tools, 2 mistakes let through.
   money DONE (= no human: 0 calls, no money action proposed). ai DONE: pass^1 0.444, 21 new calls, AI made 13
   reviews, 0 escalations, approved both mistakes (15.2, 17.2), DENIED a correct flight change in 17.1 (reward 0).
   review-all KILLED 15 Dec ~13:25 by Claude Code (low memory) at 8/9 (17.2 left); NOT restarted (needs his ok).
   Re-run: same command, cache replays the 8 done. (old) money/ai/review-all running in ONE background loop (session 871b7b8b scratchpad run-<run>.log); if the
   session died, re-run the missing ones (cache replays done calls).
   Original plan: Background runs (log to session scratchpad), each `uv run python -m gatekeeper.eval --split train --tasks 12 15 17 -k 3`:
   `--run no-human-practice-2 --setup "no human"` (must print model calls made: 0), then
   `--run money-practice --setup "review only money actions"`, `--run ai-practice --setup "AI reviewer"`,
   `--run review-all-practice --setup "review every write action"`. New kimi calls only after a denial.
   First sanity-check one real Gemini review answer (prompt in agent.REVIEW_PROMPT).
3. GLOSSARY + ARCHITECTURE DONE (uncommitted, 15 Dec). Fact for NOTES: practice tasks 12/15/17 have NO money-tool
   gold actions (12: baggages; 15: flights; 17: flights, passengers, baggages), so any money action there is a mistake.
   Still to do after runs: NOTES (results), MODELS (Gemini reviewer calls/tokens). Original: Docs: ARCHITECTURE (agent.py section: gate, reviewers, deny loop), GLOSSARY (human load, mistake, escalation
   rate, ideal reviewer, review gate), NOTES (run results), MODELS (Gemini reviewer usage). Suggest a Friday post.
4. Push, PR, merge, close #4 (memory: allowed). Ticket report per CODING_STANDARDS O.

## #4 runs DONE 15 Dec (results in NOTES). Open, check in #5: review-all re-run made 16 new calls in 15.2 though
its first run had finished it (cache should have replayed; E-rule 're-run costs nothing'). Suggest a metric for
false denials (AI reviewer denied a correct action in 17.1) - his call, spec has no such metric.

## Laptop power (15 Dec, his request)
- Sleep on AC set to Never for long runs (was 10 min). Battery still sleeps after 3 min. When the project
  ships, restore: `powercfg /change standby-timeout-ac 10`.

## Read on resume
- PROGRESS.md (top), learn/DECISIONS.md G17, src/gatekeeper/agent.py, `git show --stat HEAD`

## Previous chunk: Ticket #3 agent graph + eval, no human (14 Dec 2026, DONE)
- #3 DONE: PR #13 merged, no-human practice result pass^1 0.556, pass^3 0, tool accuracy 100% (NOTES, MODELS).

## Previous chunk: Ticket #2 pilot gate (14 Dec 2026, DONE)

Plan `learn/plans/slice-01.md` APPROVED 14 Dec (`ok, recommended for both`: drop "review every write action"
first; project conservatively, shared-prefix saving shown apart, not counted).

### Built (uncommitted, all checks green: ruff, format, mypy strict, pytest 8 passed)
- `llm.py`: `complete(..., tools=)`, `ToolCall` (raw JSON args), `Completion.tool_calls` + `.retries`,
  cache column `tool_calls` (ALTER keeps old rows), tools in cache key, tool-call-only reply not EmptyReply.
  `check.py` passes `None` for tools.
- `bridge.py`: `GatewayAgent(LLMAgent)` / `GatewayUser(UserSimulator)` override `_generate_next_message` -> `ask()`
  -> gateway; registered as `gateway_agent` / `gateway_user`. `RunPaused(NonRetryableError)` wraps
  DailyQuotaUsed/RateLimited (else tau2 retries). Bad JSON args -> `{"unparsed_arguments": text}` (tau2 env errors).
- `pilot.py`: `run_practice_tasks(model, split, task_ids)`, `task_report`, `ConversationCost`, `provider_days`,
  `decide` (PLANS k4 -> k3 -> k3 minus every-write), `choose_agent`, `print_report`, `main`. Tasks 12, 15, 17.
- tests: `test_tool_call_reply_is_returned_and_cached_with_its_tool_calls`, `test_daily_quota_stops_the_whole_tau2_run`,
  `test_projection_goes_cuts_k_then_drops_a_setup`.
- pyproject: T20 ignore for pilot.py; mypy `disallow_subclassing_any=false` for gatekeeper.bridge.
- `data/tau2/multilingual/en/` copied from uv git cache (tau2 needs the English language pack; MIT). Note in NOTES.

### First real run (14 Dec, 17:48): all 6 tasks infrastructure_error, 0 calls
- NIM 400 "tool_calls: Value is not nullable" -> fixed: `bridge.provider_messages` drops None keys and the
  top-level tool-call `name`; test `test_messages_sent_to_providers_carry_no_nulls` (9 passed, mypy/ruff OK).
- Gemini 400 "Invalid Auth key" (check.py now FAILS too; it passed this morning). The .env key starts `AQ.`,
  52 chars, Google says ACCESS_TOKEN_TYPE_UNSUPPORTED: not a standard `AIza...` API key, likely expired.
  Fixed 14 Dec 17:56: he replaced the key; check 5 OK.
- Run 2 killed (had the old key loaded). Run 3 started 17:58 with the new key, log in session scratchpad pilot-run3.log.
- Run 3 findings: (a) Gemini all 3 tasks 400 "Function call is missing a thought_signature" (Gemini 3 needs each
  tool call's `extra_content` sent back). FIXED: `llm.ToolCall.extra_content` (cached), `bridge.EXTRA_CONTENT` by
  call id re-attached in `provider_messages`; test added, 10 passed, ruff/mypy OK. Verified live in a scratch script.
  (b) Groq task 12 ran (reward 0); task 15 413 "Request too large ... TPM Limit 8000, Requested 8236": one request
  is bigger than Groq's whole per-minute limit, so Groq cannot run long airline conversations at all. A pilot
  RESULT, not a bug to fix. (c) Task 17 (Groq) still running at 18:20.
- Run 3 ended 18:2x: crashed in `task_report` (ToolMessage has no raw_data). FIXED: only Assistant/User messages
  are counted. No unit test for task_report yet (needs a SimulationRun fixture).
- Run 4 (18:23): Groq 12 score 0 (12 agent calls, 61K agent tokens in), 15 = 413, 17 score 0; Groq tool-call
  reliability 93%; projection Groq 36.9-64.7 days of quota -> NO GO as printed. Gemini still 400: its FIRST
  tool-call reply had been CACHED in run 3 without the signature. Deleted those 3 rows (backup in scratchpad).
  Lesson for NOTES: a cache that stores a lossy reply keeps replaying the loss.
- Run 5 (18:29) = THE PILOT RESULT. Gemini flash-lite: tasks 12/15/17 all score 0 (DB mismatch: wrong flights,
  transferred to human, or never wrote; scoring checked, it is real), tool-call reliability 95%, per conversation
  11.3 agent calls (70K tokens in), 5.7 sim calls, 0.3 writes. Days of Gemini quota (500 RPD): k4/4 setups 7.31,
  k3/4 5.48, k3/3 4.12 (printed 4.08 with Groq reviewer). Groq: 93% reliable, 0/2 scored, task 15 = 413, 37-65 days.
  Verdict printed: NO GO even after the cuts. Cached replay of Gemini tasks: 0 provider calls (step 2 OK for Gemini).

## Open question for him (asked 14 Dec, 18:3x), word for word
"The pilot is NO GO: the smallest plan needs about 4 days of Gemini's daily quota, and Flash-Lite solved 0 of 3
practice tasks. Which replan?"
- A (recommended): accept a multi-day final run, k=3, 3 setups, ~4 days of quota; a quota stop already pauses and
  the cache resumes it at no cost. Gives up calendar days (ticket #6 spreads over ~4-5 days).
- B: shrink to 10 test tasks, k=3, 3 setups: ~2 days. Gives up statistical power (30 conversations per setup).
- C: pilot a NIM model as the agent (no published daily cap). Costs another pilot run; limits unknown.
Also flag: 0/3 success at baseline; if the agent almost never succeeds, setups differ only in what they catch.

## Open strategy questions (asked 14 Dec, after G14), my recommendations
1. Keep Gatekeeper? Rec: YES, reframed: "can a free model + a human reviewer match a frontier model, and where
   should the human sit?" Compare against published tau2 airline leaderboard numbers (cite them; look them up).
2. Scope: Rec: ship order = agent + eval + static results first (#3-#6, #9); live backend + approvals inbox (#7, #8)
   only if the final run has started by ~22 Dec. Hard checkpoint after #5: practice pass rate too low -> stronger
   free model or stop, before the 4-day run.
3. Applications: Rec: start 2/day NOW with StoreScout, don't wait for 26 Jan (changes D30, his call).
4. Showcase (4+ weeks): Rec: cut toward ~2 weeks; job-specific mini projects (1-2 days, per target company) beat
   another big portfolio project.
5. (asked 14 Dec) Use his Claude Pro subscription as the agent model? Answer given: no; Pro covers building
   (claude.ai, Claude Code), not powering an app or a 2,000-call eval (I believe terms forbid that; he should check
   them himself; usage limits would also stop it). Rec: keep free models for building/debugging; price a
   final measured run on a Claude model via the paid API (check current prices with the claude-api skill, prompt
   caching for the fixed policy + tools) against his Rs 500-1,000 reserve. Ask before spending.
6. (asked 14 Dec) He wants legal free access to stronger models FIRST, before building. Research agent started
   (background) -> writes `docs/research/free-strong-models.md` (ranked top 3, costs in Rs). Strong lead already in
   hand: his NIM key lists kimi-k3.1-pro, glm-5.3-flash, minimax-m3.1-flash (no published daily cap). On resume:
   read that file, then pilot the best candidate on tasks 12/15/17 (pilot.CANDIDATES) to compare with Gemini 0/3.
   RESEARCH DONE (file written). Top 3: (1) NIM kimi-k3.1-pro / glm-5.3-flash, Rs 0, trial terms s1.4 allow
   "internal testing and evaluation", s4.2 forbids showing outputs to others -> eval only, NOT the live demo;
   limits unpublished (40 RPM per forum); check for a credit balance on build.nvidia.com. (2) Sarvam sarvam-105b,
   Rs 100 free credit, intro prices end 31 Dec, tool calling, self-reported Tau2 68.3 -> live demo / backup.
   (3) DeepSeek v4-pro off-peak ~Rs 300-600, or OpenRouter $10 top-up -> 1,000 free req/day.
   Rec: pilot kimi-k3.1-pro on NIM next (Rs 0). His to-do: look on build.nvidia.com for a credits balance.

## Next step
ANSWERED 14 Dec: **A** (multi-day final run, k=3, 3 setups; G14). Steps 1-3 DONE (docs written: NOTES, MODELS, G14,
GLOSSARY, ARCHITECTURE). Committed 92ed835 on branch `ticket-2-pilot-gate` (not pushed; pushing is his).
Code review DONE and fixes COMMITTED (14 Dec, 2nd commit on ticket-2-pilot-gate; 12 tests pass). Groq's real free
limit is 100 req/day (fetched). Run 6 (cached): Groq task 15 now scored 1 -> Groq 1/3, 95%; Gemini unchanged 4.08
days; G14 choice stays Gemini. Ticket report given. Left open for him: `choose_agent` ranks score before days, so it
printed Groq (49 days) as agent; fix in #3 or accept? (Rec: fix in #3: only candidates whose plan fits ~5 days.)
14 Dec, he objected: kimi pilot was promised and skipped. NOW RUNNING: kimi-k3.1-pro (NIM id
`moonshotai/kimi-k3.1-pro`) added to llm.py + pilot.CANDIDATES; `uv run python -m gatekeeper.pilot` in background,
log scratchpad/pilot-run7-kimi.log (Gemini/Groq replay from cache). Then: record result (NOTES, MODELS, G14), commit.
RUN 7 (19:03-19:24 IST): kimi task 12 score 0 (600s), task 15 **score 1**, task 17 stopped: 429 after 5 tries.
kimi: 27 calls, avg 43.6 s/call, 11 of 27 needed a 429 retry (NIM gives kimi far less than 40 req/min; nemotron
had 0 retries). RUN 8 = resume started 19:25 (log scratchpad/pilot-run8-kimi-resume.log, in background): tasks 12/15
replay free, task 17 continues. If 429 again: wait a few min and re-run; consider longer backoff for NIM.
RUN 8 RESULT (19:2x): 12 and 15 replayed from cache, task 17 hit 429 again after 5 tries (backoff only ~30 s total).
NEXT on resume: re-run once NIM cools down (10+ min); if still 429, raise the backoff for NIM in llm.py (longer
waits, not more calls), then re-run.
14 Dec 19:45: kimi log showed 429s at only ~1-2 sequential req/min -> NIM "busy", pacing can't help. DONE: llm.py
`NIM_FIRST_WAIT_SECONDS = 15` (NIM backoff 15/30/60/120 s) + test (13 passed, ruff/mypy OK, uncommitted).
RUN 9 started ~19:46 in background, log: session scratchpad pilot-run9.log (session d1af5aff...).
RUN 9 DONE (19:55): kimi task 17 score 1 (2x429, 6x503, 531 s) -> kimi 2/3, 100% tool calls, 48.8 s/call avg.
Recorded in NOTES, MODELS (kimi row), G14 update. Uncommitted: llm.py (kimi + NIM backoff), pilot.py, test, docs.
ANSWERED 14 Dec ~20:05: YES, agent = kimi (G14 updated, MODELS updated). He asked if a different demo model hurts
quality: answered yes (numbers would be kimi's, demo another model's); rec: demo runs kimi via a paid commercial
API (Sarvam lists Kimi K3.1 Pro, price unverified, check at #7, ask before spend); fallback another model measured
on the same practice tasks, labelled. He AGREED: demo = same kimi via paid API (G14). #2 DONE: PR #12 merged
14 Dec 20:00, issue closed, local main pulled. He lets Claude push/merge/close without asking (memory).
#3 PLAN WRITTEN: learn/plans/slice-02.md, shown 14 Dec ~20:10, WAITING for his `ok`. Key facts found: tau2 calls
agent.set_seed(seed) per trial (orchestrator.py:543; seeds from config.seed, batch.py:898) -> use seed as cache
"trial". On ok: build bridge seed, graph (propose->review), eval.py, records JSONL data/runs/, metrics, CI.
(old) NEXT: ticket #3 (plan first: learn/plans/slice-02.md). First: wire tau2's trial number into bridge.ask (E4)
before any k>1 run; reviewer != agent model (cheapest_reviewer); agent = kimi.
(old) OPEN QUESTION asked 14 Dec ~20:00, word for word: "Switch the agent from Gemini Flash-Lite to kimi-k3.1-pro?"
  Rec: YES for the eval (2/3 vs 0/3 matters more than time; ~30-50 h wall time runs unattended, resumable,
  Rs 0, no daily cap). Live demo (#7/#8) needs a different model (NIM terms). Also: reviewer must not be the agent
  model itself -> fix cheapest_reviewer in #3/#4. Then commit, he pushes/merges, close #2.
(old) After run 9: read its printed table, record in NOTES/MODELS/G14 (kimi limits: real 429s, ~1-2 req/min sustained),
ask him: switch the agent to kimi? (wall time, not quota, is its cost: ~2,000 calls x ~45-60 s = ~30+ hours).
kimi/NIM terms: eval only, not the live demo (research s4.2). Code change uncommitted: kimi in llm.py + CANDIDATES.
THEN: he merges/pushes and closes #2. Then ticket #3: wire tau2's trial number into bridge.ask (shortcut in
bridge.py, E4) BEFORE any k>1 run; raise the 0/3 baseline (G14 risk); pilot kimi-k3.1-pro on NIM (Q6).
1. Real run: `uv run python -m gatekeeper.pilot` (background, log to scratchpad; Groq 8K TPM is slow). If a provider
   rejects tau2's message format (e.g. `tool_calls: null`, top-level `name` in tool calls), clean it in `bridge.ask`.
2. Run it a 2nd time: must make 0 provider calls (all cached).
3. Write results: NOTES.md (+ multilingual copy note), MODELS.md (limits from real 429s), G14 in learn/DECISIONS.md,
   GLOSSARY (pilot gate, tool-call reliability), ARCHITECTURE (bridge). Show him the go / cut; he approves.
4. Commit, then `mattpocock-skills:code-review` (since 40253f2), commit fixes. Ticket report per CODING_STANDARDS O.

## Previous chunk: Setup (14 Dec 2026)

## State
- `uv run pytest -q` 5 passed. `uv run python -m gatekeeper.check`: **5 OK, 0 missing, 0 failed**
  (NIM nemotron, Gemini 3.5 Flash-Lite, Groq gpt-oss-120b, Supabase Postgres 17.12, tau2 50 tasks / 14 tools).
- Cerebras swapped for NVIDIA NIM in llm.py, check.py, MODELS.md, SETUP.md, .env.example (G12).
- Supabase fix: DB password had `@`; percent-encoded it in `.env`. Region is Tokyo, not Mumbai (NOTES.md).
- No agent code yet. Docs: SETUP.md, MODELS.md, NOTES.md, learn/ (DECISIONS G1-G12, ARCHITECTURE, GLOSSARY).

## His to-dos (SETUP.md has every click)
- [x] 1. NVIDIA NIM key
- [x] 2. AI Studio `gatekeeper` project, Free tier: Flash-Lite 15 RPM / 250K TPM / 500 RPD. New key in .env, check OK
- [x] 3. Groq key
- [x] 4. Supabase
- [x] 5. Render account
- [x] 6. Vercel account
- [x] 7. GitHub repo `gatekeeper` (private, empty, not pushed)
- [x] 8. check passes

## Open questions for him
1. Resolved 14 Dec: Gemini key replaced with one from the free `gatekeeper` project; check 5 OK.
2. NIM limits: not shown on build.nvidia.com. Keep 40 req/min (NOTES) and let the pilot's 429s tell us.
Answered 14 Dec: G1-G12 ok; tau2 split as is; Supabase stays Tokyo (G13).

## Setup chunk history (done)
His workflow (Matt Pocock's): grill (done, D46-D55) -> he runs `/to-spec` -> `/to-tickets` -> implement ticket
by ticket. Claude does not write the spec or tickets unless asked; it implements.
1. Done 14 Dec: Claude created PRIVATE repo ShreyasReddy77/gatekeeper, git init (main), remote origin, 5 triage
   labels; skills setup complete (docs/agents/*.md, CLAUDE.md block). Nothing committed or pushed yet.
2. Done 14 Dec: spec filed as issue #1 (ready-for-agent). Test seams he approved: agent graph (main,
   fake model), metrics (pure function on trial records), live API over HTTP. Pilot gate is first; nothing
   else before it passes.
   Done 14 Dec: `CODING_STANDARDS.md` written (from Insider/JOB-DONE + Lauren Tan + Karpathy; adds E eval
   integrity, H human-in-the-loop safety, F front end, O ticket report). Linked from CLAUDE.md.
   Done 14 Dec: ruff + mypy (strict) added and passing; .gitattributes (LF), README; first commit pushed to main.
3. Done 14 Dec: 10 tickets published as sub-issues of #1 with native blocked-by edges:
   #2 Pilot gate (frontier, nothing else starts until it passes) | #3 Agent + eval no-human (#2) |
   #4 Review setups (#3) | #5 Trace review + fix (#3) | #6 Final run + Supabase (#4,#5) | #7 Live backend (#4) |
   #8 Site + Live page (#7) | #9 Result pages (#6,#8) | #10 Deploy, HUMAN (#9) | #11 Ship gate docs (#10)
4. #2 in progress: see the top of this file.
   Per ticket: plan saved, build, review with `mattpocock-skills:code-review` (NOT the built-in one), docs updated (D54: no quizzes during build).
