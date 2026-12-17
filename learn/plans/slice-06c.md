# Slice 06c - A stranger understands the site in 30 seconds

**What:** rewrite the headlines and intro text so that a first-time visitor (a founder or interviewer, about 30
seconds, PRODUCT.md) learns in this order: what was built, why it matters, what was found, and who built it.
Copy only: no new pages, no new data, every number still read from the results rows.

**Why:** today Home opens with "0 of 14 mistakes stopped..." with no context. A stranger does not know what agent,
what mistakes, or why anyone should care, and nothing says who made it. The site is part of his job application,
so it has to sell the work and him.

```mermaid
flowchart LR
  A[Eyebrow + question headline<br/>what and why] --> B[Two-sentence problem<br/>why it matters] --> C["0 of 14" finding<br/>+ what I'd deploy] --> D[Chart] --> E[Footer: who built it]
```

## Options

| Option | Good | Bad | Chosen? |
|---|---|---|---|
| A. Keep the number first, add a one-line eyebrow above it | Smallest change | A big "0 of 14" still lands before the reader knows the question | no |
| B. Question as the headline, two sentences on why, then the "0 of 14" finding and the recommendation | Reads top to bottom like a pitch: problem, finding, answer | The hero is no longer number-first, as the design brief asked (brief updated) | **yes (recommended)** |
| C. Long landing page (Problem / What I built / Results / About me sections) | Room for everything | A 30-second visitor won't scroll; it repeats Results | no |

## Draft copy (Home, top)

- Eyebrow: `AIRLINE SUPPORT AGENT · REAL BENCHMARK · FICTIONAL AIRLINE`
- Headline (serif): **An AI support agent can cancel bookings and send refunds. Which of its actions should a *human*
  approve first?**
- Why: "Approve everything and someone clicks all day. Approve nothing and the agent's mistakes reach customers. I
  built an airline support agent and ran it under four review setups on a public benchmark, to measure the
  trade-off instead of guessing."
- Finding: big **0 of 14**, then "mistakes stopped by reviewing only money actions, the obvious place to put a human:
  none of the agent's mistakes involved money."
- Answer: "What I'd deploy: a human approves every action that changes a booking. It stopped all 21 mistakes in its
  run, for about 1 click per conversation (measured with a simulated reviewer who never errs)."
- Buttons stay: Watch a replay / See the results.

## Other text

- Footer on every page: "Built by Shreyas Reddy · <links> · Fictional airline, real public benchmark (tau2-bench airline)."
- Results headline: "Four setups, one agent" -> "Same agent, four ways to review it", plus one line on what the
  table shows.
- Replay: keep; one line on why replays matter ("check any number by watching the conversation behind it").
- Report: headline unchanged (Letter print has only 12 px spare).
- Link preview text (metadata description): "I built an airline support agent and measured which of its actions a
  human should approve: 4 review setups, 20 benchmark tasks, 3 tries each."
- Voice: first person "I" (he built it alone; "we" would overclaim).

## Open questions (his call)

1. Footer links: which of GitHub profile / LinkedIn URL / email? Recommended: GitHub profile + LinkedIn (email
   invites spam on a public page). He gives the URLs.
2. Name as shown: "Shreyas Reddy"? (git user is ShreyasReddy77.)

## Files

`web/app/page.tsx`, `web/app/layout.tsx`, `web/app/results/page.tsx`, `web/app/replay/page.tsx`,
`docs/DESIGN-BRIEF.md` (hero line), `learn/DECISIONS.md` (G25). Check: build, Home 390/1280/360, Report still 1 page.
