# Decisions (Gatekeeper)

Short versions of portfolio decisions D46-D55 (`C:\My-Portfolio\DECISIONS.md` has the full ones). Newest last.

## G1 - A new project 3 on tau2-bench, ship about 28 Dec 2026 (D46)
- **Chosen:** a multi-step, action-taking support agent on tau2-bench's airline domain, about 12 days.
- **Given up:** Insider (closed 11 Dec, not shipped).
- **Interview:** "I closed a project with a negative result and used the time on a harder benchmark."

## G2 - Rs 0 (D47)
- **Chosen:** free tiers only; Insider's paid AI Studio key is never used; `llm.py` refuses any paid call.
- **Interview:** "The whole eval ran on free tiers, cached so a re-run costs nothing."

## G3 - Pilot before building (D48)
- **Chosen:** day 1 runs 3 tasks per free model (Cerebras qwen-3.8-27b, Gemini Flash-Lite on a new free key,
  Groq gpt-oss-120b) and measures calls, tokens, errors and score per task. The full eval must fit in 2 days
  of free quota, or it is cut before more code is written.
- **Given up:** starting with the fun parts (UI, backend).
- **Interview:** "Before building I measured what one task costs, and sized the eval to the quota I had."

## G4 - Frameworks allowed: LangGraph (D49)
- **Chosen:** the best tool per task; each slice plan names what the framework hides.
- **Given up:** the "I wrote the agent loop myself" story.
- **Interview:** "I used LangGraph for state, checkpoints and human interrupts, and I can show you what it does underneath."

## G5 - Real backend, Phoenix tracing (D50)
- **Chosen:** a real service, not a replay-only site; Arize Phoenix self-hosted instead of Langfuse.
- **Given up:** Temporal and Cloud Run (not free without a card); the zero-risk static demo as the only front end.
- **Interview:** "I traced it with Arize Phoenix because that's what your users run."

## G6 - The headline: where the human sits (D51)
- **Chosen:** one agent, 4 review setups: no human / review every write action / review only money actions
  (cancel, certificate) / an AI reviewer that calls a human when unsure. Per setup: pass^4 and human load.
  In the eval the human is an ideal reviewer built from tau2's gold actions (43 of 50 tasks have them).
  Airline only, k=4; the pilot may cut k or a setup.
- **Given up:** retail and telecom; a rules-as-code headline.
- **Risk:** the setups may differ little; the pilot shows it before the UI is built.
- **Interview:** "Reviewing only money actions kept most of the gain at a fraction of the clicks" (real numbers after the run).

## G7 - Told as a forward-deployed engagement (D52)
- **Chosen:** discovery doc, MCP integration, trace review with a failure taxonomy and one measured fix,
  runbook, one-page deployment report, live ops dashboard.
- **Interview:** "I treated the benchmark like a customer: discovery, integration, traces, a fix I measured, and a report their ops lead could act on."

## G8 - Live stack (D53)
- **Chosen:** FastAPI + LangGraph in Docker on Render free; Next.js + Tailwind on Vercel; Supabase for
  LangGraph checkpoints, the approvals inbox (Realtime), results tables, RLS; airline tools behind a FastMCP
  server in the live app; the eval runs the same graph inside tau2's runner. Cap hit or model down: a recorded
  replay with a note, never an error.
- **Given up:** Cloud Run, Temporal, HF Spaces, a static-only site.
- **Interview:** "An approval can wait hours and survive a restart, because the paused conversation is a checkpoint in Postgres, not a thread in memory."

## G9 - Build fast, learn later in "Ground Zero" (D54)
- **Chosen:** during builds only the slice plan, DECISIONS, ARCHITECTURE and GLOSSARY are written; the
  walkthrough, predict-and-break and quiz move to a full interview system after shipping.
- **Given up:** understanding each slice the day it is built.
- **Interview:** "I built first and then drilled myself on every layer, from tokens up to why each choice beat the alternative."

## G10 - Name, metrics, UI (D55)
- **Chosen:** name Gatekeeper. Metrics: pass^1, pass^4 (headline; pass^3 since G14), human load, mistakes stopped, mistakes let
  through, escalation rate, tool accuracy, cost and time per conversation. 5 pages: Home (4-setup chart), Live
  chat + approvals inbox, Trace replay, Results, Deployment report. Calm and premium; amber means "a human is needed".
- **Interview:** "Amber on the page always means one thing: a human is needed." (Superseded by G23: one coral
  accent that also marks human moments.)

## G11 - Setup choices (14 Dec 2026)
- tau2 is pinned to one git commit (d922290, 7 Dec 2026) so tasks and scorer never shift mid-project.
  It needs Python >=3.12,<3.14, so the project does too.
- tau2 installed from git ships no data: its airline data (MIT) is copied into `data/tau2/` and
  `gatekeeper/__init__.py` points `TAU2_DATA_DIR` there.
- The cache key includes the trial number: pass^4 needs 4 real answers, not 1 answer replayed 4 times.
- **Interview:** "I pinned the benchmark to a commit, so my number and the leaderboard's mean the same thing."

## G12 - Pilot models after Cerebras fell out (14 Dec 2026)
- **Chosen:** agent candidates Gemini 3.5 Flash-Lite (new free AI Studio project) and Groq gpt-oss-120b; customer
  simulator NVIDIA NIM `nemotron-3.5-lightning-30b-a3b` (Gemma 4 on AI Studio as fallback). Separate providers
  give the agent and the simulator separate quotas; one simulator for every setup keeps the comparison fair.
- **Given up:** Cerebras (needs a card) and its 1M tokens/day.
- **Interview:** "I split the agent and the simulated customer across two free providers so neither starved the other's quota."

## G13 - Split and region (14 Dec 2026)
- **Chosen:** tau2's own airline split as is: 30 practice (train), 20 test. Supabase stays in Tokyo.
- **Given up:** the ~20/30 split first sketched in D51 (not comparable with others); a Mumbai database (only live-app latency).
- **Interview:** "I used the benchmark's official split, so my test number means what everyone else's does."

## G14 - Pilot gate result and replan (14 Dec 2026, ticket #2)
- **Measured (3 practice tasks per model, run 5, `uv run python -m gatekeeper.pilot`):** Gemini 3.5 Flash-Lite: tool-call reliability 95%, 0 of 3 solved,
  11.3 agent calls (70K input tokens) and 5.7 simulator calls per conversation. Groq gpt-oss-120b: 93% reliable,
  0 of 2 solved; on task 15 one request (8,236 tokens) was bigger than Groq's whole 8,000 tokens/min limit (413).
- **Verdict:** NO GO under D48's 2-day rule. Smallest plan (k=3, 3 setups) needs 4.1 days of Gemini's 500 req/day.
- **Chosen (his call, option A):** keep the full test split and run the final eval over several days: agent
  Gemini Flash-Lite, AI reviewer Groq gpt-oss-120b (review prompts assumed to fit 8K tokens/min: not measured yet, check in #4), k=3, setups: no human, review money
  actions, AI reviewer. Headline becomes pass^3. A daily-quota stop pauses the run; the next day's run replays
  the cache and continues.
- **Given up:** the 2-day budget (ticket #6 now spans ~4-5 days); "review every write action"; pass^4.
  Rejected: 10 test tasks (~2 days, half the evidence) and piloting a NIM agent (unknown limits, another pilot).
- **Risk:** 0 of 3 practice tasks solved. If the agent rarely succeeds alone, the setups differ mostly in which
  mistakes a reviewer stops; tickets #3 and #5 (trace review + fix) must raise the baseline first.
- **Update, run 6 (after the code review, same command, from the cache):** Groq's real free limit is 100 req/day,
  not 1,000 (Groq's rate-limit page). Groq's task 15 finished on the re-run and scored 1: Groq 1 of 3, 95%. As the
  agent Groq would need 49 days of quota, so the choice stays Gemini (4.08 days). As AI reviewer Groq needs 0.62
  days at k=3. Tool-call reliability counts tool refusals as failures: a lower bound.
- **Update, runs 7-9 (kimi-k3.1-pro on NIM, piloted at his request):** 2 of 3 solved (Gemini 0, Groq 1), 100%
  reliable tool calls. No daily cap, but slow and often busy: 48.8 s per call, 429/503 retries on about half the
  calls (NIM backoff raised to 15-120 s). Cost is wall time, not quota: k=3, 3 setups = 180 conversations x 11.3
  agent calls ~ 2,000 calls ~ 30 h at 49 s/call (~50 h at run 9's 85 s), before the AI reviewer's calls. NIM trial
  terms allow evaluation only, so the live demo needs another model.
- **Chosen (his call, 14 Dec):** agent kimi-k3.1-pro on NIM for the eval, replacing Gemini Flash-Lite. Gemini
  stays available as an AI reviewer candidate; the reviewer must not be the agent's own model (fix in #3/#4).
  Live demo (#7, agreed 14 Dec): the same kimi model through a paid commercial API (Sarvam lists Kimi K3.1 Pro;
  price unverified) so the demo's quality matches the measured numbers. Any spend is asked first.
- **Given up:** calendar time (~30-50 h of unattended running instead of ~4 days of quota waits, about the same).
- **Interview:** "The pilot said my plan needed four days of free quota, not two, so I made the run resumable
  and spent calendar time instead of cutting the test set in half. Then a slower but stronger free model solved
  2 of 3 practice tasks to Flash-Lite's 0, so I traded speed for a baseline worth reviewing."

## G15 - Agent graph and eval records (14 Dec 2026, ticket #3)
- **Chosen:** the LangGraph graph (propose -> review) runs inside `GatewayAgent`: one graph run = one agent turn,
  and tau2 keeps the conversation loop, the tools and the scorer. Trial identity in the cache key = tau2's
  per-trial seed (tau2 calls `agent.set_seed`). One trial record per conversation in `data/runs/<run>.jsonl`,
  never overwritten. pass^k = tau2's own formula (per task C(c,k)/C(n,k), averaged). Tool accuracy = share of
  actions run whose tool result was not an error. Review decisions ride on the assistant message's `raw_data`.
- **Given up:** a graph that owns the whole conversation and runs tools itself (would re-implement tau2's
  orchestrator, so scores would stop matching the leaderboard); trial index 0..k-1 as the cache key (tau2 never
  passes it to the agent); SQLite or Supabase for records now (Supabase arrives in #6); a checkpointer (nothing
  pauses until a human reviews, #4/#7).
- **Interview:** "I put the agent graph inside the benchmark's agent slot, so the benchmark still runs the tools
  and the scoring and my numbers stay comparable with everyone else's."

## G16 - Live backend and Live page dropped (15 Dec 2026, D56)
- **Chosen (his call):** tickets #7 (MCP tools, FastAPI, Postgres checkpoints, approvals) and #8's Live page are
  dropped; #9 takes over the site setup from #8 and #10 deploys only the site to Vercel. The measured eval and its
  result pages carry the project. A live backend returns only if a company-specific project needs one.
- **Given up:** a live chat with an approvals inbox, Supabase checkpoints and Realtime, the MCP server, the paid
  kimi API for the demo (G14). The 4 review setups, k=3 and the full test split stay (no cut to the measurement).
- **Interview:** "I cut the live demo, not the measurement: the business question is answered by the numbers."

## G17 - Review setups: gate, reviewers, denials, mistakes (15 Dec 2026, ticket #4)
- **Chosen:** setups `no human` / `review every write action` / `review only money actions` / `AI reviewer`.
  Write tools = tau2's own WRITE marking on AirlineTools (book_reservation, cancel_reservation,
  update_reservation_flights, update_reservation_baggages, update_reservation_passengers, send_certificate).
  **Money tools = cancel_reservation, send_certificate** (G6, his call 15 Dec over the plan's 5 tools: keeps a real
  contrast with review-all). AI reviewer reviews every write. Reviewers return a `Review` (action, decision, by
  human/AI, model call); an escalation goes to the ideal reviewer, the human path in the eval.
  **Ideal reviewer:** approves an action only if it matches a task gold action by tau2's `compare_with_tool_call`.
  **Rule for the 7 tasks without gold actions** (train 0, 10, 28, 34, 46; test 26, 31): their gold list is empty
  and tau2 scores "write nothing", so the ideal reviewer denies every write there. **Mistake** = a proposed write
  the ideal reviewer would deny, flagged in every setup; the metrics count one mistake per wrong action (name +
  arguments) per conversation, so a retry after a denial is not a second mistake stopped (code review, 15 Dec). **Denial:** the action never runs; the agent gets a
  rejected tool result and proposes again in the same turn; after 3 denied proposals the turn ends with a fixed
  "I can't complete that action" reply (not an error: an error would drop the conversation's records). An approved
  action in the same message as a denied one is held back. AI reviewer = Gemini 3.5 Flash-Lite (his call, Q2).
  No interrupt/checkpointer (his call, Q1): every eval reviewer answers at once, and the live inbox is gone (G16).
- **Given up:** LangGraph interrupt + checkpointer (H6 no longer applies); a copied write-tool list; money = 5 tools.
- **Interview:** "The gate reads the benchmark's own read/write marking, and the ideal reviewer uses the benchmark's
  own action comparison, so 'mistake' means exactly what the scorer would punish."

## G18 - Communicate scoring: substring, not tau2's LLM judge (15 Dec 2026, ticket #5)
- **Found:** train task 3 finished its conversation, then crashed in scoring: tau2's COMMUNICATE check ("did the
  agent tell the customer X") calls a pinned OpenAI judge by default, and we have no paid key (401). 5 of 30 train
  tasks have such a fact (3, 7, 11, 14, 23); every fact is a number ('4', '1628', '327', ...). Tasks scored before
  this (12, 15, 17, 0, 1, 4) have none, so their results are unchanged.
- **Options:** (a) tau2's `substring` scorer, the original tau-bench rule: free, deterministic, exact for numbers;
  (b) point the judge at a free model through the gateway: a second model inside the score, not the pinned one
  anyway; (c) pay OpenAI: against the zero-spend rule. **Chosen: (a)**, one config line in `eval.py` (his ok).
- **Given up:** tau2's official leaderboard scoring (it requires the pinned semantic judge). A correct number said in
  words ("four") would fail substring; we report scores as "tau2 airline, substring communicate scoring".
- **Interview:** "The benchmark's scorer itself called a paid model; I switched to its original substring rule,
  which checks numeric facts exactly and makes every score free and repeatable."

## G19 - Fix for the taxonomy: a code check on bag updates (15 Dec 2026, ticket #5)
- **Found:** 15 practice conversations, 5 failures: 3 simulator, 1 baggage allowance (17.2: Gold economy = 3 free,
  agent used 2), 1 early transfer (12.2). Baggage had the most evidence (also the 3.0 near-miss on membership).
- **Options:** (a) a prompt rule "read the allowance table carefully": cheap, but the model already has the table and
  misread it; (b) a deterministic check in the graph: free bags = policy table[membership][cabin] x passengers, from
  the reservation and user records the tools returned, block `update_reservation_baggages` if nonfree != max(0,
  total - free) and tell the agent why; (c) a fix for the simulator failures: not ours to fix. **Chosen: (b)** (his ok).
  Runs in every setup before any reviewer, so it costs a human nothing. Checked against all 5 gold bag updates in
  tasks.json: it agrees with each (task 17 needs the cabin after the flight change, so it reads the latest record).
- **Result:** 10/15 -> 11/15 on the same conversations; only 17.2 changed (NOTES). 5 new model calls.
- **Changes the setups:** "no human" now means "every action that passes the policy check runs": the check is
  part of the agent in every setup, so #6 compares human placement on top of it. A blocked action is kept in the
  record (`blocked`) and counts like a denial: a blocked mistake is stopped, a blocked correct action is a
  correct action denied (code review, #5).
- **Given up:** an update made before the records were read passes unchecked (shortcut in code); bookings are not
  checked (no failure needs it); the table is copied from the policy, so a policy change needs a code change.
- **Interview:** "When the model got policy arithmetic wrong, I didn't ask it to try harder: I moved the arithmetic
  into code that checks the write before it runs, and measured it on the same seeded conversations."

## G20 - How the traces are made (15 Dec 2026, ticket #5)
- **Chosen:** one manual LLM span inside `llm.complete` (cached calls traced too, so a free replay gives full traces),
  not OpenInference's OpenAI auto-instrumentor (misses cached calls, one more dependency); tool spans made when the
  result reaches the next agent turn, not by patching tau2 (E2); a GUARDRAIL span per approval and per policy check;
  tracing only with `--trace`, so CI and plain runs need no Phoenix server. Plan: learn/plans/slice-04.md.
- **Given up:** real tool durations (the span's time is not the tool's; tools take ms); one conversation at a time
  (the session id is a module global, shortcut in tracing.py).
- **Interview:** "Every model call goes through one function, so one span there traces every call, even the ones
  replayed from cache."

## G21 - Final run: CI, resume, time, results table (15 Dec 2026, ticket #6)
- **Chosen (plan slice-05, agreed with /implement):** 4 setups, k=3 (G14, G16). One command `gatekeeper.final`
  runs no human first, then the other 3 replaying its cache. 95% CI by bootstrap over tasks (10,000 draws, seed 0):
  a task's 3 trials are not independent, so a Wilson interval on 60 conversations would be too narrow and has no
  pass^3. A busy NIM (503/504/429 after all retries) waits 10 min and resumes from the cache; only a daily quota stops.
- **Found while building:** time per conversation was tau2's clock, so every replayed call (a resume, or a setup
  replaying no human's calls) counted at cache speed. The cache now keeps each call's first latency and records sum
  model-call latency (tool time, a few ms, left out). Old cache rows replay as 0 ms; test tasks are all new rows.
  Latency is the answering call only: free-tier pacing and 429/503 backoff (up to 120 s) are not the agent's speed.
- **Found in review:** tau2 turns a timeout or dropped connection into an `infrastructure_error` conversation with
  reward None, which would be saved for good as an agent failure. The final run retries those (3 tries, 10 min
  apart) and saves nothing while any remain; it also refuses to publish a setup that is not 20 tasks x k=3.
  Caveat for the write-up: a bootstrap over 20 tasks runs a little narrow, and gives a zero-width interval when
  every task scores the same.
- **Supabase:** `sql/results.sql`, one row per setup, upsert on `setup`. This project grants new tables to no API
  role, so the file grants anon SELECT only, plus RLS with one select policy. Checked: anon GET 200, POST and DELETE 401.
- **Given up:** a Wilson interval (one formula, wrong here); per-trial rows in Supabase (nothing in #9 needs them).
- **Interview:** "My confidence interval resamples tasks, not conversations, because three tries at the same task
  are not three independent samples."

## G22 - Result pages (16 Dec 2026, ticket #9)
- **Chosen (plan slice-06, agreed with /implement):** a static Next.js 16 + Tailwind 4 site in `web/`
  (`output: "export"`) that reads Supabase `setup_results` once, at build time, so a paused free Supabase project
  cannot empty the site. Traces: all conversations, slimmed by `gatekeeper.export_traces` (tool results cut to
  2,000 characters, reviews joined by call id) into committed JSON; featured traces picked by a rule (first of each
  kind), not by hand. The recommended setup comes from a rule fixed before the results: among setups whose pass^3 is
  not below review-all's 95% lower bound, the fewest human clicks (`web/lib/recommend.ts`, node tests). Chart:
  hand-written SVG with a CSS reveal. Practice data builds only with `GATEKEEPER_PRACTICE=1`, under a banner.
- **Changed while building:** no `motion` (Framer Motion) dependency: the trace player's moves are a few CSS
  transitions, so a library added weight and nothing else. The report prints in light colours even on a dark screen
  (the dark tokens are `screen` only) and fits one page at A4 and at Letter, checked by printing to PDF.
- **Found in review:** amber marks only human decisions, so policy blocks and AI-reviewer nodes stay neutral and
  <kbd>H</kbd> skips them (the plan said ticks for policy blocks too; the brief's amber rule wins), and the featured
  cards are neutral. The final export now refuses a setup without its conversations file, and the practice export
  refuses test tasks. `GATEKEEPER_PRACTICE=1` on Vercel would still ship practice data, under its banner: #10 must
  set only the two Supabase variables.
- **With the final numbers (17 Dec):** the rule picked no human (pass^3 0.45, not below review-all's lower bound
  0.35, 0 clicks), so Home says "100% fewer human clicks". No human and the AI reviewer tie on clicks and pass^3; the
  rule names no tie-break past pass^3, so the fixed setup order decides (rows come back in `SETUPS` order, no human
  first). It happens to pick the better of the two (pass^1 0.667 vs 0.650, 0 vs 3 correct actions denied), but that
  is luck of the order, said here rather than patched after seeing the result. `SUPABASE_URL` must be the bare
  project URL (`lib/data.ts` adds `/rest/v1`; the repo `.env` holds it with the suffix).
- **Given up:** new results show only after a rebuild (one Vercel redeploy); the human's "time it took" on a review
  (the eval's ideal reviewer answers at once, so any number would be invented); page tests (spec: none).
- **Interview:** "The site reads the results at build time, so it keeps working when the free database pauses, and
  the rule that picks the recommended setup was written and tested before the final numbers existed."

## G23 - Site look: variant A, warm dark (16 Dec 2026, ticket #9)
- **Problem:** he looked at the finished pages and did not like the UI or colours ("generic AI template, too plain,
  hard-to-read numbers"); the fonts stayed (Instrument Serif, Inter, JetBrains Mono).
- **Options (each built as a real Home page at /preview/a|b|c on a scratch branch, then deleted):** A warm
  near-black with hairline frames and coral + violet corner squares (after primora.xyz); B light with one salmon band
  and crop marks (after typesafe.ai, toned down); C warm light with a page grid and coral + violet.
- **Chosen:** A, on every page. One fixed theme, no light/dark switch; the report still prints light (print tokens
  in `globals.css`). Tokens renamed `amber-*` to `human-*`; coral is the site accent and also marks human moments.
  Shared `components/Frame.tsx` draws the frames and squares; corners are square everywhere but chart dots.
- **Given up:** "amber means one thing" (the brief's first rule, G22's review fix): coral now also appears on
  buttons and headings, so the label and the H key carry the meaning. No light theme for readers who prefer one.
- **Interview:** "I built three real versions of the home page with the real numbers and picked by looking at
  them, not by describing them; the chosen one is a fixed warm-dark theme that still prints light."

## G24 - Lead with the mistakes finding; recommendation rule changed after the results (17 Dec 2026, slice-06b)
- **Problem:** the site led with "100% fewer human clicks" and recommended "no human", while no human let 14 wrong
  actions through. A support founder reads that as "14 bookings changed wrongly and you say no human is needed".
- **Options:** keep the first rule and change only the hero (hero and chart note contradict); change the rule
  quietly (dishonest); change it openly and show what the first rule picked (chosen).
- **Chosen:** rule v2 = the first rule among setups that let no mistake through (`recommend`); the first rule stays
  as `recommendBeforeResults` and Results + Report say what it picked and that the condition came after the results.
  It now recommends review every write action. Hero: "0 of 14" wrong actions stopped by reviewing only money actions
  (none of the mistakes involved money), then review every write's 21 stopped, 0 through, 110 clicks per 100.
- **Given up:** a rule fully fixed before the results; the big "fewer clicks" number.
- **Interview:** "My pre-set rule only looked at reliability, so it recommended no human while 14 wrong actions went
  through. I changed it in the open and the site still shows what the old rule picked: a rule that ignores harm is
  the wrong rule for a support desk."

## G25 - The site explains itself before it shows a number (17 Dec 2026, slice-06c)
- **Problem:** Home opened with "0 of 14 mistakes stopped..." A stranger did not know what agent, what mistakes, why it
  matters, or who built it. The site goes with job applications, so it has to sell the work and the builder.
- **Options:** add one line above the number (number still lands first); question headline, then why, then the
  number and what I'd deploy (chosen); a long landing page with About-me sections (30-second visitors don't scroll).
- **Chosen:** eyebrow + question headline ("Which of its actions should a human approve first?") + two "why"
  sentences, then "0 of 14" + "What I'd deploy". First person "I" (built alone). Footer on every page: "Built by
  Shreyas Reddy" linking to his GitHub profile only (no email or LinkedIn, his call). Results/Replay get one line
  on what the page is for; the Report headline stays (Letter print has 12 px spare).
- **Given up:** the number-first hero from the design brief; a few seconds before the big number shows.
- **Interview:** "Founders give a link 30 seconds, so the page states the question, why it matters, then the
  answer, in that order. The number means nothing until you know what it answers."

## G26 - Deploy: Vercel Git integration, two build-time keys, repo private until the ship gate (17 Dec 2026, #10)
- **Problem:** founders open a link, they do not clone a repo. The site must go online without any key reaching a
  visitor, and Shreyas does the clicks (accounts and keys are his).
- **Options:** Vercel Git integration, import the repo (chosen); `vercel deploy --prebuilt` from his laptop (manual
  each time, easy to forget); a wizard script vs. written steps (both: SETUP.md section 5 plus a one-off wizard that
  puts the values on his clipboard so no key is shown on screen).
- **Chosen:** project root `web/`, only `SUPABASE_URL` (bare, the site adds `/rest/v1`) and `SUPABASE_ANON_KEY`.
  Every push to `main` rebuilds; new Supabase results need a redeploy. Repo stays private until #11. Live at
  https://gatekeeper-mauve-theta.vercel.app. Checked live: all 9 page kinds 200 at 360/390/1280 px, no console
  errors, no horizontal scroll, numbers equal Supabase, no key or Supabase URL in any shipped file.
- **Given up:** a site that updates on its own when results change (needs a server; a rebuild is enough here).
- **Interview:** "The keys exist only while Vercel builds the site; what ships is plain HTML, so there is nothing for
  a visitor to steal and nothing to go down when the free database pauses."

## G27 - Ship gate: README leads with the mistakes finding (17 Dec 2026, #11)
- **Problem:** the README still said "no agent yet"; founders reach the repo from the site's footer.
- **Options for the README's one number:** "0 of 14" mistakes stopped by money-only review, with review-every-write's
  21 stopped at 1.1 approvals (chosen: same finding as the site hero, G24, and the only difference the run can show);
  pass^3 0.55 vs 0.45 (familiar, but the intervals overlap); "$0 for 240 conversations" (true, but not the finding).
- **Chosen:** README = one sentence + that number + live link + Home screenshot and chart (taken from the live site),
  full table with intervals and a "how to read it" paragraph, Design decisions, What didn't work, Run it. Engagement
  docs in `docs/` (DISCOVERY, RUNBOOK, VIDEO-SHOT-LIST); `INTERVIEW.md` at the root, questions only; study guide in
  `learn/`. Screenshots go stale if Home changes: retake them then.
- **Given up:** a README that leads with reliability; a launch video in this slice (next, /brag-slim).
- **Interview:** "The README says the same thing as the site in its first sentence, with the number the run can
  actually defend, and right under the table it says what the run cannot show."
