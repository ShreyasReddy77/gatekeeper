# Discovery: where should the human sit?

Written as the first document of an engagement with a support team about to put an AI agent in front of customers.
The customer is fictional (an airline from a public benchmark); the work, the data and every number are real.
Pilot numbers: NOTES.md "pilot gate (ticket #2)", MODELS.md, `learn/DECISIONS.md` G14.

## The problem

The agent can change bookings: cancel, rebook, add bags, change passengers, issue compensation certificates. Each
wrong change costs money or a customer. The support lead has three obvious answers and no data for any of them:

- **No human.** Cheapest, but every mistake reaches the customer.
- **A human approves every change.** Safe, but someone clicks Approve all day and much of the point of automation goes.
- **Something in between**: review only the money actions, or let a second model review and call a human when unsure.

The question to answer with numbers: **which setup keeps most of the reliability for the fewest human clicks, and
which mistakes does each one let through?**

## Who it is for

| Who | What they need from this |
|---|---|
| Support / ops lead | Which setup to switch on, what it costs in reviewer time, what slips through |
| Founder / CTO | Whether the agent is ready, and evidence they can trust (intervals, replays), not a demo |
| The reviewer | Only the actions that need a person; reads never wait for approval |

## What "good" means

Decided before any building, measured per setup:

- **Reliability:** pass^k, the share of tasks the agent gets right on every one of k tries (tau2's definition),
  with a 95% interval. pass^1 too.
- **Human load:** approvals asked per conversation.
- **Harm:** wrong actions stopped and let through; correct actions wrongly denied.
- Also: escalation rate, tool accuracy, cost and time per conversation.
- **Fair test:** tau2-bench airline's official split (30 practice tasks to build and tune on, 20 test tasks touched
  only by the final run), one customer simulator for every setup, and an ideal reviewer built from tau2's gold
  actions in place of a tired human.
- **Budget:** Rs 0. Free model tiers only, every call cached so a re-run costs nothing.

## Constraints found in discovery

- tau2 ships its airline data only in its repo: copied at a pinned commit (d922290, MIT) so tasks and scorer never
  shift.
- tau2's "did the agent say X" check calls a paid OpenAI judge. Switched to its original substring rule (G18): free,
  deterministic, exact for the numeric facts the airline tasks check.
- No free provider without a card gave the quota originally planned (Cerebras needs a card; NOTES, 14 Dec).

## The pilot: 3 practice tasks per model, before building anything

The rule (G3): the full eval must fit in 2 days of free quota, or the plan is cut before more code is written.

| Agent model (free tier) | Tasks solved | Valid tool calls | What limited it |
|---|---|---|---|
| Gemini 3.5 Flash-Lite (500 requests/day) | 0 of 3 | 95% | The smallest plan (k=3, 3 setups) needed 4.1 days of quota |
| Groq gpt-oss-120b (100 requests/day, 8,000 tokens/min) | 1 of 3 | 95% | One request (8,236 tokens) was larger than the per-minute limit; a full eval would need 49 days |
| kimi-k3.1-pro on NVIDIA NIM (no published daily cap) | **2 of 3** | **100%** | Slow: 48.8 s per call, about half the calls retried on 429/503 |

Per conversation the agent made about 11.3 model calls (74K input tokens for kimi); the simulator about 6.

**Verdict:** NO GO under the 2-day rule. Decision (G14): keep the full 20-task test split, use kimi as the agent,
k=3 instead of 4 (headline pass^3), and make the run resumable so it could run unattended for as long as it took.
The final run took about 33 hours (15 Dec 20:47 to 17 Dec 06:01).

## What the pilot and practice runs changed

- **A setup was nearly cut, then kept.** The Gemini quota plan dropped review every write action (G14); with the
  agent on NIM, which has no daily cap, all 4 setups went back in (G16, G17).
- **Fix the agent before comparing reviewers.** Trace review of 15 practice conversations found 5 failures (3 the
  simulator's, 1 bag-allowance misread, 1 early transfer). One code check on bag updates took it from 10 to 11 of 15
  (G19). It runs in every setup, before any reviewer.
- **The live demo was cut for time** (G16, D56). It would also have needed a paid model: NIM's trial terms allow
  evaluation only (G14). The measurement answers the business question; the site replays all 240 recorded conversations instead.

## Answer (final run, 20 test tasks x 3 tries per setup)

Reviewing only money actions stopped 0 of the agent's 14 wrong actions: none of them involved money. A simulated human
(an ideal reviewer) approving every write action stopped all 21 wrong proposals at 1.1 approvals per conversation. Reliability intervals
overlap across all 4 setups. Recommendation: review every write action. Full table in README.md and on the site.
