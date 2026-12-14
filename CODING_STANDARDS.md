# Coding standards

How code is written and **proven** in Gatekeeper. The Standards axis of every code review
(`mattpocock-skills:code-review`) checks the diff against this file. Every rule has an ID, so a finding
can cite it ("breaks E2"). **Hard** rules are violations. Rules marked *(judgement)* are flagged as
"possible" and argued, not enforced. `CLAUDE.md` wins where the two disagree.

Built from Insider's and JOB-DONE's standards. The sources:
- **Matt Pocock:** deep modules, testing through seams, one shared domain language, two-axis review.
- **Lauren Tan** ("All Code Is Slop (Except Mine)"): verification comes first; every repeated
  correction becomes a deterministic check; design the wrong choice away.
- **Andrej Karpathy:**
  - Think before coding, keep it simple, make surgical changes, define what success looks like.
  - Keep the AI on a short leash: small diffs that a human can check in one read.
  - Become one with the data: read raw outputs before changing anything.
  - Start from a baseline and change one thing at a time.

Gatekeeper's added risks are eval integrity (E) and human-in-the-loop safety (H). Those two sections
matter most.

## K. Before writing code (hard)

- **K1. State assumptions; don't guess.** If a ticket can be read two ways, name both and ask. If a
  simpler approach exists than the one asked for, say so before building.
- **K2. Turn the ticket into checks first.** Before coding, write down what "done" means as checks:
  a test name or a command with its expected output. Work until they pass. "Make it work" is not a
  goal. "`test_money_only_pauses_refund_not_baggage` passes" is.
- **K3. Surgical changes.** Touch only what the ticket needs. Don't "improve" nearby code, comments
  or formatting. Remove orphans your own change created. Point out other dead code; don't delete it.
- **K4. Small diffs.** One ticket, one concern, small enough to review in one sitting. If a diff
  grows past that, split the ticket before going on.

## V. Verification: done means proven (hard)

"It should work" is not done. A change is done when the evidence below exists and the review can see it.

- **V1. One test per acceptance criterion.** Name it after the behaviour in plain words, so the test
  list reads like the ticket.
- **V2. Test through the seams in spec #1, not the insides:**
  - **the agent graph:** one conversation with a given review setup and reviewer, the model faked
    through `Gateway` with a fake `Provider`. Assert which actions paused, what the reviewer decided,
    what actually ran, and that the trial record is complete;
  - **metrics:** a pure function from trial records to metrics, checked on hand-built records;
  - **the live API over HTTP:** in-memory checkpointer, fake model, a simulated restart.

  Fake only at the edge of the system: the provider, the clock (`sleep=`) and the checkpointer.
  Never mock our own functions. Tests never touch the network or spend quota.
- **V3. Every fix comes with a test that failed before the fix.**
- **V4. Before every commit:** `uv run ruff check`, `uv run ruff format --check`, `uv run mypy src tests` and
  `uv run pytest -q` all pass. Their last lines go in the report (see O).
- **V5. Run every command you write down,** in a docstring, the README, `NOTES.md`, `SETUP.md`, the
  runbook or a plan. A command that fails as written is a bug.
- **V6. A real run for model-facing changes.** A change to a prompt, a tool description, the graph,
  a reviewer or the simulator gets one real run on practice tasks only, the smallest set that shows
  the change. Read its trace in Phoenix before calling it done.
- **V7. Numbers come from a query or command, never from counting by eye.** Any number in `NOTES.md`,
  the README, the report, the website or a post is the output of a query on trial records or the call
  log, and that query is written next to it. This makes `CLAUDE.md`'s "Numbers: real only" checkable.
- **V8. Measured data is never destroyed by accident.** Code refuses to overwrite an existing run's
  records. Tests write to `tmp_path`. Dropping or rewriting tables in `data/` or Supabase needs his
  approval first.

## E. Eval integrity (hard)

The headline number is only worth something if these hold.

- **E1. Test tasks are sealed.** Building, prompt tuning, trace review and the measured fix use only
  the 30 practice tasks (tau2 `train`). The 20 test tasks run only in the final measured run. Code
  that selects tasks takes the split as a required argument, never a default.
- **E2. tau2 decides the score.** Scoring, the customer simulator and the airline environment come
  from tau2, pinned to commit d922290. Never re-implement them or patch them locally. If tau2 seems
  wrong, write it in `NOTES.md` and ask him.
- **E3. Same conditions for every setup.** Within one comparison, every review setup gets the same
  agent model, simulator model, tasks, k and prompts. Only the setup changes. One change at a time;
  a run with two changes measures neither.
- **E4. A trial is a real attempt.** The trial number is part of the cache key (G11). Never reuse a
  cached answer from another trial.
- **E5. Metrics come from trial records only,** never from live state or logs scraped afterwards. A
  metric that a record cannot support means the record gets a new field, not a workaround.
- **E6. Baselines first.** The pilot runs before the agent, and "no human" runs before the other
  setups. A new idea is compared against the last measured baseline, not against memory.
- **E7. Look before you fix.** Read the raw conversations and traces of the failures, then name the
  failure type with a count, and only then change anything. A fix without a before/after count on
  practice tasks does not count as the measured fix (G7).

## H. Human in the loop: safety (hard)

- **H1. An action under review never runs before an approve.** The pause sits before the tool call,
  never after it.
- **H2. A denied action never runs.** The agent gets a tool result saying it was denied, and the
  conversation goes on.
- **H3. One decision per approval.** A second approve or deny on a decided approval is refused. An
  action never runs twice.
- **H4. One review gate.** A single function decides whether an action needs review, from the tool
  name, its arguments and the setup. Read tools never need review. No second copy of this logic
  anywhere, the UI included.
- **H5. Reviewers are interchangeable.** The ideal reviewer, the AI reviewer and the human inbox sit
  behind one interface (action in, approve / deny / escalate out). The graph never checks which
  reviewer it has.
- **H6. Paused state lives in the checkpointer,** never in process memory, so a restart loses nothing.

## D. Design: deep modules, one way in

- **D1. Deep modules (judgement).** A small interface with a lot behind it. Today's ways in:
  `Gateway.complete`, plus the review gate, the reviewer interface, the graph's entry point, the
  metrics function and the API routes as their tickets land. New behaviour goes behind one of these,
  or becomes a new module whose docstring says in one sentence what it hides.
- **D2. One way in (hard).**
  - Every model call (agent, simulator, AI reviewer) goes through `Gateway.complete`. Nothing calls
    `openai`, `litellm` or a provider SDK directly.
  - The live agent reaches airline tools only through the FastMCP server. The eval uses tau2's own
    environment.
  - Supabase is written only by the backend and the eval, never by the front end.
- **D3. Frameworks are used, not wrapped (judgement).** LangGraph is allowed (G4). Use its state,
  checkpointer and interrupt directly. Don't add a layer over them. Each ticket plan says in one line
  what the framework hides.
- **D4. Make the wrong state impossible (judgement).** Data that crosses a boundary is a pydantic
  model: model replies, API bodies, trial records, approvals and result rows. A closed set (review
  setup, decision) is a `Literal` or an enum, never a bare `str`. If a rule can be a type, it is a type.
- **D5. Errors (hard).**
  - Agent tools return errors **as text** to the model and never raise.
  - All other code raises.
  - Catch only the exact errors you handle (`DailyQuotaUsed`, `RateLimited`).
  - Never catch an error and carry on silently.
  - The live app's one allowed fallback is the recorded replay with a note (G8).
- **D6. No speculative code (hard).** No option, flag, parameter, hook or abstraction without a story
  in spec #1 or a second real use.
- **D7. Limits are named constants** in the module that owns them. Until the pilot freezes a limit,
  it carries the comment `Until the pilot sets it.`

## L. One domain language (hard)

- **L1.** Names in code, tests, commits, API fields, UI text and docs use `learn/GLOSSARY.md` exactly:
  task, trial, run, conversation, review setup, reviewer, ideal reviewer, AI reviewer, approval,
  write action, money action, human load, mistake stopped, mistake let through, pass^k, practice tasks,
  test tasks. Don't invent synonyms: not "episode" for trial, not "HITL mode" for review setup, not
  "eval set" for test tasks.
- **L2.** A new concept enters the glossary the same day it enters the code.

## R. Readable enough to explain in an interview

Shreyas must explain every line, so these rules win over brevity.

- **R1. Every function has type hints (hard).** Add a docstring when the name alone doesn't say what
  the function does and why.
- **R2. Comments say *why*, never *what* (hard).** A known limit uses exactly
  `shortcut: <the limit>, <when to upgrade>`. A comment may not excuse a hack; fix the cause. (Lauren
  Tan bans comments; this project keeps "why" comments because they are part of how he learns.)
- **R3. Plain over clever (judgement).** Code reads top to bottom like nanoGPT: one obvious path,
  little indirection. A long lambda, a dense comprehension, a positional `row[7]` or metaprogramming
  needs a one-line reason in the ticket plan.
- **R4. Names reveal the thing (judgement).** No one-letter names outside a short loop.

## F. Front end (Next.js + Tailwind)

- **F1. `docs/DESIGN-BRIEF.md` is the spec for the UI (hard).** Colours only through its tokens, never
  raw hex in components. Amber only when a human is needed. `vivid` at most once per screen. No item
  from its anti-patterns list.
- **F2. Every number shown comes from the result tables (hard).** No hard-coded metrics in components,
  no count-up animations, no placeholder numbers left in.
- **F3. TypeScript strict, no `any` (hard).** API responses are typed at the edge.
- **F4. Accessible by default (hard).** The whole approval card works by keyboard, `aria-live` on the
  inbox, `prefers-reduced-motion` respected, usable at 360 px.
- **F5. Checked in a browser (hard).** A UI change is done only after it is seen working at desktop
  and 360 px widths, light and dark.

## S. Slop: rejected on sight (hard)

- Dead code, commented-out code, unused imports, parameters or files.
- `TODO` without a ticket number (`TODO(#7)`).
- `print` or `console.log` debugging left in; files changed or reformatted with no reason in the ticket.
- Defensive checks for impossible cases inside trusted code. Validate at boundaries only.
- A new dependency for what a few lines or the standard library already do.
- Tests that cannot fail, test a private helper's internals, or repeat another test.
- Prompt edits that pile on CAPITALS or "IMPORTANT" instead of fixing the cause found in the trace.
- Docs that restate the code; invented numbers; the words "production-grade", "scalable", "robust",
  "seamless", "blazing", "enterprise".
- Copying a pattern that breaks a rule here just because it is already in the codebase. The codebase
  is the agent's biggest input, so slop spreads. Fix the original instead.

## W. Windows and files (hard)

- Python `>=3.12,<3.14` (tau2 needs it), managed with `uv`. Every command works in Windows PowerShell
  with `uv run ...`.
- Every text read and write names `encoding="utf-8"`. Text files use LF line endings.
- Paths are `pathlib.Path`, anchored to the project folder (as `DEFAULT_DB_PATH` is), never the
  current directory.
- Every SQLite connection is closed (`with closing(...)`), because Windows keeps open files locked.
- Secrets live in `.env`, which is gitignored. Only public tau2 data is sent to models.

## O. What a finished ticket hands back (hard)

Every ticket ends with a short report, so the review and Shreyas see the same evidence:

1. **What changed:** one line per file.
2. **Proof:** the last lines of ruff, mypy and `uv run pytest -q`, plus each real-run or browser check with its result.
3. **Numbers:** each new number with the query that produced it (V7).
4. **Shortcuts:** each new `shortcut:` comment.
5. **Not checked:** what was not verified, and any risk he must know about.

## C. Turn corrections into checks

Prose is the weakest layer. When the same review finding appears **twice**, make it deterministic
(a test, a type, a lint rule, or a design that makes the mistake impossible) and note it here.

| Check | Enforces | State |
|---|---|---|
| `uv run pytest -q` | V1-V3, E, H | On; runs before every commit |
| GitHub Actions (tests + eval from cache on every push) | V4 on every push | Planned (spec #1) |
| `uv run ruff check` + `uv run ruff format --check` (unused imports, sorted imports, `print`, blind `except`, one format) | S, D5, R3 | On (14 Dec); `check.py` may print and catch all, since it is a report |
| `uv run mypy src tests` (strict) | R1, D4 | On (14 Dec); tau2 has no types, so its imports are untyped |
| `tsc --strict` and `next lint` | F3, S | Arrives with the front-end ticket |
