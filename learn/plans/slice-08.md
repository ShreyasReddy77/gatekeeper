# Slice 08 - Ship gate documents (ticket #11)

**What it builds.** No code. The engagement and ship-gate documents, every number copied from the final run's
records (NOTES "Ticket #6: final run, result", Supabase rows) or the pilot (NOTES, G14):

| File | What it holds |
|---|---|
| `docs/DISCOVERY.md` | The problem, who it is for, what "good" means, the pilot's numbers and what they changed |
| `docs/RUNBOOK.md` | Run the eval and the final run, recover from a busy NIM / quota stop / killed run, redeploy the site, Supabase pause |
| `README.md` | One sentence + one real number, screenshot of the live Home, live link, fictional airline + tau2-bench (MIT), results table, Design decisions, What didn't work, run it |
| `INTERVIEW.md` | 15 questions only; he answers them in a `drill` |
| `learn/STUDY-GUIDE.md` | One page: pitch, problem, diagram, 5 decisions, real numbers, 3 things that failed, 10 likely questions |
| `docs/VIDEO-SHOT-LIST.md` | 60-90 s shot list; he records it |

**Why.** Founders open the repo from the site's footer. Today the README says "no agent yet": the first thing they
read is wrong. The discovery doc and runbook finish the forward-deployed story (G7).

```mermaid
flowchart LR
  R[(final run records<br/>NOTES #6, Supabase)] --> RM[README<br/>one number]
  P[pilot<br/>NOTES, G14] --> D[DISCOVERY]
  G[DECISIONS G1-G26] --> RM & SG[STUDY-GUIDE] & I[INTERVIEW]
  N[NOTES: what failed] --> RM & SG
  S[SETUP, scripts, NOTES errors] --> RB[RUNBOOK]
  L[live site] -->|agent-browser| SS[screenshot.png] --> RM
```

## Decisions

| Decision | Option | Good | Bad | Chosen? |
|---|---|---|---|---|
| README's one number | "0 of 14": reviewing only money actions stopped none of the agent's 14 wrong actions; every write stopped all 21 at 1.1 approvals per conversation | Same finding as the site hero (G24); surprising; true to the digit | Needs one clause of context | **yes** |
| | pass^3 0.55 vs 0.45 | Familiar metric | Intervals overlap: a difference 20 tasks cannot show | no |
| Screenshot | Live Home at 1280 px, taken by agent-browser, `docs/screenshot.png` | Real page, real numbers | Goes stale if Home changes | **yes** |
| Video | Shot list only (the ship gate asks for it; he records) | His voice, no new tool | He spends ~1 h | **yes** |
| | Also a /brag-slim launch video, read from the installed plugin's skill file (no settings change, no restart) | A video in the README today | Heavy: many tool calls and renders; own chunk | **after this slice, his call** |
| Where docs live | `docs/` for engagement docs, `INTERVIEW.md` at the root, study guide in `learn/` | As the global rules name them | none | **yes** |

## Steps

1. Branch `slice-08-ship-gate`. Screenshot of the live Home (sub-agent, agent-browser).
2. Write the six files; check every number against NOTES / Supabase rows.
3. Code review (`mattpocock-skills:code-review`), fixes, merge, close #11.
4. His steps: make the repo public (GitHub, Settings > Danger zone), record the video, write the Friday post.

**Friday post (one line):** "Reviewing only money actions stopped none of my support agent's 14 mistakes, because
none of the mistakes involved money."
