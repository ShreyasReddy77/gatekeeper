# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Founders of small AI companies, and hiring interviewers, who open the link from Shreyas's job application and
give it about 30 seconds. Their job: see where a human should sit in an AI support agent, and believe the number.

## Product Purpose
Gatekeeper is one real eval: an airline support agent on tau2-bench airline (fictional airline, public benchmark),
run under 4 review setups (no human, review every write action, an AI reviewer, and the recommended setup). The
site shows task reliability against human clicks for each setup, so a founder can see the trade-off and the
recommended setup at a glance. Success: the visitor leaves knowing the headline number and trusting it.

## Positioning
Measured, not claimed. Every number comes from the run itself, with 95% confidence intervals, and every
conversation can be replayed step by step, including the moments a human approved or denied an action.

## Operating Context
Opened from a job application or a founder email, often on a laptop, sometimes on a phone. The Deployment report
is printed or saved as a PDF (A4 and Letter, one page).

## Capabilities and Constraints
- Static Next.js site (output: export) on Vercel; data from Supabase at build time, or practice rows when
  `GATEKEEPER_PRACTICE=1`.
- Pages: Home (headline number + 4-setup chart), Results (table), Replay (trace player), Report (printable).
- No live backend (dropped, G16).

## Brand Commitments
- Name: Gatekeeper.
- Fonts are fixed (his call, 16 Dec 2026): Instrument Serif, Inter, JetBrains Mono.
- One fixed theme, no automatic dark mode; print is always light.
- Moments where a human acts stay visibly marked.

## Evidence on Hand
- Real eval numbers (final run in progress; practice rows in `web/data/practice-results.json`).
- Exported traces under `web/data/`.
- No users, customers, testimonials or logos exist. Never invent them.

## Product Principles
- Real numbers only: every number traces to a run log; projections are labelled estimates.
- Show the mechanism (chart, trace replay), don't describe it.
- Honest caveats beside the claim (k, task count, fictional airline).
- Readable in 30 seconds: the headline number and the chart must be instantly clear.
