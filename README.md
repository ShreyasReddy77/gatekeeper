# Gatekeeper

An AI airline support agent run under 4 review setups on a public benchmark: reviewing only money actions stopped
**0 of its 14 wrong actions**, while a simulated human approving every write action stopped all 21 it proposed, at 1.1
approvals per conversation.

**Live site:** https://gatekeeper-mauve-theta.vercel.app (results, chart, every conversation replayable, a one-page
deployment report)

 **30-second launch video** (with voiceover):

 

https://github.com/user-attachments/assets/e29792db-41af-48eb-bada-dd470bf65152



![Gatekeeper home page: the question, "0 of 14", and how it was tested](docs/screenshot.png)

The airline is **fictional**. The benchmark is real and public:
[tau2-bench](https://github.com/sierra-research/tau2-bench) airline (Sierra Research, MIT licence), pinned to commit
d922290; its data is copied in `data/tau2/` with its licence (`data/tau2/LICENSE-tau2-bench`).

## The question

A company that puts an AI agent in front of customers has to decide where the human sits. Approve every action and
someone clicks all day; approve nothing and the agent's mistakes reach customers. I measured 4 setups instead of
guessing:

| Setup | Tasks right on all 3 tries (pass^3, 95% interval) | pass^1 | Human approvals per conversation | Wrong actions stopped / let through | Correct actions denied |
|---|---|---|---|---|---|
| No human | 0.45 (0.25-0.65) | 0.667 | 0 | 0 / 14 | 0 |
| Review only money actions | 0.45 (0.25-0.65) | 0.667 | 0.08 | 0 / 14 | 0 |
| **Review every write action** | **0.55 (0.35-0.75)** | **0.717** | **1.10** | **21 / 0** | 0 |
| AI reviewer (a second model) | 0.45 (0.25-0.65) | 0.650 | 0 | 1 / 14 | 3 |

20 test tasks x 3 tries = 60 conversations per setup, 240 in all. Agent: kimi-k3.1-pro; customer simulator:
nemotron (both NVIDIA NIM free tier); AI reviewer: Gemini 3.5 Flash-Lite (free tier). Cost: $0. Source:
`data/runs/final-*.jsonl`, recomputed with `uv run python -m gatekeeper.metrics <file>`.

**How to read it.** All four pass^3 intervals overlap: 20 tasks cannot separate the setups on reliability. The
mistake counts can. None of the 14 wrong actions was a cancellation or a certificate, so "review only money actions"
changed nothing. Stopped counts are not comparable across setups: a denied agent tries again, so review-every-write
saw 21 wrong proposals where no human saw 14. In the eval the human is an **ideal reviewer** built from tau2's gold
actions, so 1.10 is a lower bound on a real person's effort, not a measured human.

![The 4 setups: pass^3 against human clicks per 100 conversations](docs/chart.png)

## How it works

```mermaid
flowchart LR
    T["tau2 runner<br/>customer simulator + scorer"] --> A["agent graph (LangGraph)<br/>propose -> policy check -> review gate"]
    A --> R["reviewer: none / ideal human / AI"]
    A --> L["llm.py: one door for every model call<br/>cache, pacing, retries, $0 cap"]
    A -->|records| F["data/runs/*.jsonl"] --> M["metrics.py"] --> S[("Supabase")]
    S -->|at build time| W["Next.js site on Vercel"]
    A -.->|spans| P["Arize Phoenix (local)"]
```

The agent graph sits in tau2's own agent slot, so tau2 still runs the tools and the scoring and the numbers mean what
the benchmark's mean. The review gate reads tau2's own read/write marking; a denied action never runs and the agent
is told so. Details: `learn/ARCHITECTURE.md`.

## Design decisions

From `learn/DECISIONS.md` (G-numbers):

- **Pilot before building (G3, G14).** 3 practice tasks per free model before any other code. It said the plan
  needed 4.1 days of Gemini quota, not 2, and that kimi solved 2 of 3 tasks to Gemini's 0. I switched the agent to
  kimi and made the run resumable instead of cutting the test set.
- **The agent inside the benchmark (G15).** One graph run per agent turn inside tau2's runner, so tau2 keeps the
  conversation, tools and scorer.
- **"Mistake" means what the scorer punishes (G17).** The ideal reviewer approves an action only if it matches a gold
  action by tau2's own comparison; money actions = cancel and certificate.
- **The fix from trace review is code, not a prompt (G19).** The model misread the bag allowance table, so a check
  computes free bags from the policy and blocks a wrong update before it runs: 10 -> 11 of 15 practice conversations.
- **Intervals over tasks, not conversations (G21).** A bootstrap over the 20 tasks, because 3 tries at one task are
  not 3 independent samples.
- **Static site, data read at build time (G22, G26).** Keys exist only during the Vercel build; when the free
  database pauses, the site keeps working.
- **The recommendation rule changed in the open (G24).** See below.

## What didn't work

From `NOTES.md`:

- **My first recommendation rule.** Fixed before the final run, it looked only at pass^3 and clicks. With every
  interval overlapping it picked "no human", which let 14 wrong actions through. I added "lets no mistake through";
  the site still shows what the first rule picked.
- **Reviewing only money actions.** It looked like the obvious middle ground and stopped nothing: the agent's
  mistakes were flight, bag and passenger changes, not refunds.
- **The AI reviewer.** It stopped 1 of 14 mistakes and denied 3 correct actions, below no human on pass^1.
- **The first agent model.** Gemini Flash-Lite solved 0 of 3 pilot tasks; Groq's free tier allowed 100 requests a
  day (an eval would need 49 days).
- **A cache that stored a lossy reply.** Gemini replies cached before a fix lacked their thought signature and kept
  replaying the error until those rows were deleted.
- **tau2's scorer called a paid model.** Its "did the agent say X" check needs an OpenAI judge; I switched to its
  original substring rule (G18), so scores are "tau2 airline, substring communicate scoring", not the official
  leaderboard's.
- **Cut, not failed:** the live chat with an approvals inbox, the MCP server and Postgres checkpoints (G16). Cut for
  time (D56); the measurement answers the business question, and a live demo would also have needed a paid model (G14).

## Run it

Windows PowerShell, Python 3.12 (3.13 removed `audioop`, which tau2 needs), [uv](https://docs.astral.sh/uv/). Keys: `SETUP.md`. Operating it (runs,
resumes, redeploys): `docs/RUNBOOK.md`.

```powershell
uv sync
Copy-Item .env.example .env   # then fill in the keys; SETUP.md says where each comes from
uv run python -m gatekeeper.check
uv run python -m gatekeeper.metrics data/runs/final-no-human.jsonl   # recompute a result, no keys needed
```

Checks (CI runs the same on every push):

```powershell
uv run ruff check
uv run ruff format --check
uv run mypy src tests
uv run pytest -q
```

## Where things are

- `docs/DISCOVERY.md`: the problem, who it is for, what good means, the pilot. `docs/RUNBOOK.md`: how to operate it.
- `src/gatekeeper/`: gateway (`llm.py`), tau2 bridge, agent graph, eval, metrics, final run, trace export.
- `web/`: the Next.js site. `sql/results.sql`: the results table and its read-only access.
- `learn/`: decisions (G-numbered), glossary, architecture, slice plans, study guide. `INTERVIEW.md`: practice questions.
- `MODELS.md`: the free models and their limits. `NOTES.md`: what was tried and what did not work.
