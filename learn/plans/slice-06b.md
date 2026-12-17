# Slice 06b - Lead with the mistakes finding (before #10 deploys)

**What it changes.** The site's headline and recommendation. Today Home says "100% fewer human clicks" and
recommends "no human", while no human let 14 wrong actions through. A support founder reads that as "your agent
changed 14 bookings wrongly and you say no human is needed". The strongest finding is buried: reviewing only money
actions stopped none of the agent's mistakes (none involved money); reviewing every write stopped all of them.

**Why now.** The live URL goes into the README, the video and every application. The first screen must hold up.

```mermaid
flowchart LR
  S[(setup_results<br/>4 rows, unchanged)] --> R[recommend.ts<br/>rule v2: + 0 mistakes let through]
  S --> H[hero: money-only<br/>stopped 0 of 14]
  R --> P[Home chart note,<br/>Results bar, Report]
  H --> P
  V1[rule v1 result<br/>'no human'] -->|shown, labelled| Rep[Report + Results:<br/>'changed after the results, why']
```

## Decisions

| Decision | Option | Good | Bad | Chosen? |
|---|---|---|---|---|
| The rule | **v2, openly: among setups with pass^3 not below review-all's 95% low AND 0 mistakes let through, fewest clicks. Report and Results say the v1 rule picked "no human" and why it was changed after the results** | Honest; recommendation a founder can defend; the change itself is a good interview story | It is a post-hoc rule, and we say so | **yes (recommended)** |
| | Keep v1, change only the hero | Smallest change | Hero and "no human needed here" contradict each other | no |
| | Change the rule silently | none | Dishonest; anyone diffing the repo sees it | never |
| Hero number | **"0 of 14": wrong actions stopped by reviewing only money actions. Then: "None of the agent's mistakes involved money. Reviewing every write stopped every one (21 stopped, 0 through) for about 1 click per conversation."** | Surprising (the obvious place for the human is wrong), then the fix in one line | A big 0 on the first screen | **yes (recommended)** |
| | "21 stopped, 0 through" with review every write | Positive | An ideal reviewer stopping everything is expected, so no surprise | no |
| | "55%" pass^3 with review every write (the code's existing branch) | No new copy | Inside every other setup's interval; weakest claim | no |

v2 always has an answer: the simulated reviewer of every write denies every mistake, so that setup always has
0 let through. Numbers stay computed from the 4 Supabase rows; no number is typed into the page.

## Files

`web/lib/recommend.ts` (rule v2, new hero) + `recommend.test.ts`, `web/app/page.tsx` (hero copy),
`web/app/results/page.tsx` and `web/app/report/page.tsx` (rule wording + the v1 note), chart note becomes
"the human sits here" on review-every-write (existing branch). Then build, browser check (Home, Results, Report at
360/390/1280, report prints on one page), code review, DECISIONS G24, NOTES "what didn't work".

## After this

#10 deploy (slice-07), then #11 ship gate: README with a `/brag-slim` launch video like StoreScout's. The brag
plugin is enabled only for `C:\Sales-Agent`; I add it to this repo's `.claude/settings.json`, you restart Claude
Code. The mp4 stays local (gitignored); you drag it into the README on GitHub so it plays inline (needs the repo
public, which #11 decides).
