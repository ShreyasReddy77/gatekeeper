# Slice 06 - Result pages: Home, Results, Trace replay, Deployment report (ticket #9)

**What it builds.** The Next.js + Tailwind site from `docs/DESIGN-BRIEF.md`, in a new `web/` folder: the design
tokens, type and motion rules, then the 4 pages. Two data sources only: Supabase `setup_results` (the 4 rows that
`gatekeeper.final` writes) and trace files exported from the final run's conversation files. Plus one small
Python command, `gatekeeper.export_traces`, that makes those trace files.

**Why.** The final run answers "where should the human sit"; these pages are how a founder sees the answer in
seconds and checks it. Nothing here changes the measurement.

**Where.** Built in the worktree `C:\Gatekeeper-site` (branch `ticket-9-result-pages`), so the folder the final
run uses (`C:\Gatekeeper`, on `main`) never changes while it runs.

```mermaid
flowchart LR
  F[final run<br/>data/runs/final-*.jsonl<br/>+ .conversations.jsonl] --> S[(Supabase<br/>setup_results, 4 rows)]
  F --> X[export_traces<br/>slim + mark human moments] --> T[web/data/traces/*.json<br/>committed]
  S -->|read at build time, anon key| B[next build<br/>static pages]
  T --> B
  B --> H[Home: hero number + 4-setup chart]
  B --> R[Results: table + 95% CI]
  B --> P[Trace replay: jump to each human moment]
  B --> D[Deployment report: one printable page]
```

## Pages

| Page | Shows | Data |
|---|---|---|
| Home `/` | Eyebrow `FICTIONAL AIRLINE · REAL EVAL`, hero number, one sentence, 4-setup scatter (x = human clicks per 100 conversations = `human_load` x 100, y = reliability), recommended setup in `vivid`, the chart reveal (wow #2). "Watch it live" becomes "Watch a replay" (Live page dropped, G16) | setup_results |
| Results `/results` | One row per setup: reliability % with 95% CI, pass^1, human clicks, mistakes stopped / let through, correct actions denied, cost and tokens per conversation; recommended row with the `vivid` bar; one card per setup under 480 px | setup_results |
| Trace replay `/replay`, `/replay/[id]` | Index: featured conversations (rule below) and the full list by setup. Player: step rail, tool calls folded, amber nodes and scrubber ticks for each review or policy block, <kbd>H</kbd> jumps to the next human moment (wow #3) | trace files |
| Report `/report` | One column, 68ch: the recommendation, the numbers per setup, what the human reviews, how it was measured, caveats (k=3, 20 tasks, substring scoring, simulator failures, fictional airline, real public benchmark). `window.print()` to one A4 page | setup_results |

Every page footer: "Fictional airline, real public benchmark (tau2-bench airline)."

## Decisions (agree before code)

| Decision | Option | Good | Bad | Chosen? |
|---|---|---|---|---|
| When the site reads Supabase | **At build time** (static pages, `output: "export"`) | the site keeps working when the free Supabase project pauses after 7 idle days; fast; no key in the browser | new results need a rebuild (one click on Vercel) | **yes** |
| | In the browser at each visit | new rows show at once | a paused project = an empty site in front of a founder | |
| Traces | **JSON files exported from the final run, committed in `web/data/traces/`** | no new table or RLS; reviewed in the PR; the spec allows "result tables or recorded traces" | ~2 MB in git | **yes** |
| | A Supabase `traces` table | all data in one place | new table, upsert code and RLS for data that never changes | |
| Which traces | **All 240 (4 setups x 20 tasks x 3), slimmed** (messages, tool calls, results cut to 2 KB, reviews joined by call id) | any conversation can be checked; same code for 1 or 240 | ~2 MB | **yes** |
| | Only a few hand-picked | smaller | hand-picking looks like cherry-picking | |
| Featured traces | **By rule, from the records:** first conversation of each kind: a mistake a review stopped, a mistake let through, a correct action denied, an AI escalation to the human | no cherry-picking; same rule on any data | a kind with no example is simply missing | **yes** |
| Reliability on the chart (y) | **pass^3** (the headline, spec: pass^k) with pass^1 in the tooltip and table | matches the spec's headline | wider CI on 20 tasks | **yes** |
| | pass^1 | narrower CI | not the headline | |
| Recommended setup | **Rule fixed now, before the results:** among setups whose pass^3 is not below review-all's 95% CI lower bound, the one with the fewest human clicks; tie: higher pass^3. Review-all always qualifies, so there is always an answer | decided before seeing the numbers, so it cannot be tuned to them; if "no human" wins, we publish that | 20 tasks: the CI is wide, so the rule leans to fewer clicks | **yes** |
| Hero number | **"% fewer human clicks than reviewing every write" for the recommended setup**, the sentence gives its pass^3; if review-all is the recommendation, the hero is its pass^3 instead | answers the business question in one number | two cases to build | **yes** |
| Cost column | **Shown as $0.00 (free tiers) plus tokens per conversation** | true; tokens are the real cost driver | $0 looks odd; the sentence explains | **yes** |
| Human "time it took" on the approval node (brief, wow #3) | **Dropped**: the eval's human is the ideal reviewer and answers instantly; show decision and who decided | no invented number | a little less drama | **yes** |
| Dev data before the run ends | **Practice runs (train tasks) through the same export, shown with a "PRACTICE DATA" banner; a production build refuses them** | real code path, real (train) numbers; cannot ship by mistake | the banner check is one more line | **yes** |
| Tailwind | **v4** (current 4.3): tokens as CSS variables in `@theme`, light + `.dark` | current; no config file | the brief says `tailwind.config` (v3 wording); same idea | **yes** |
| Chart | **Hand-written SVG** (4 dots, Pareto line, CSS reveal) | no library; the brief asks for CSS only | ~80 lines | **yes** |
| Motion | `motion` (Framer Motion's current package) for the trace player only | the brief's tool | one dependency | **yes** |
| Tests | `node --test` (Node 24 runs TypeScript as is) for the recommend rule and hero number; pytest for the export (human moments joined, test-seal and completeness checks) | no test framework added | pages themselves are not tested (spec) | **yes** |

**What the framework hides.** Next.js turns each page into static HTML at `next build` (`generateStaticParams`
makes one page per trace); `next/font` downloads the 3 fonts at build and serves them from the site.

**Not in this slice:** the Live page (G16), the deploy (#10), README and screenshots (#11).

## Order of work (3 sessions, one PR)

1. Site setup (tokens, type, layout, footer), data layer (Supabase at build, practice fixture with banner),
   `export_traces` + tests, Home and Results.
2. Trace replay: index with featured traces, player, <kbd>H</kbd> jump, scrubber ticks, mobile bottom bar.
3. Report + print stylesheet; checks at 360/390 px, keyboard only, reduced motion, light and dark; code review
   (`mattpocock-skills:code-review`); docs. The PR is merged only after step 4 of "After the run" below.

## Rules while the final run is going

- Work only in `C:\Gatekeeper-site`. Never check out, pull or merge in `C:\Gatekeeper` until the run has
  finished (a daily-quota restart runs whatever is checked out there).
- No changes to `src/gatekeeper/final.py` or anything it imports; `export_traces` is a new file.
- `PROGRESS.md` is kept in `C:\Gatekeeper` only (the worktree copy is stale); committed after the run.
- No model calls in this slice.

## After the run: integration checklist

1. `final-status.txt` says finished; `final.log` ends with "4 rows written to Supabase setup_results".
2. Close #6 as planned: real numbers into NOTES.md (with the command), then commit PROGRESS/NOTES on `main`.
3. Check the data: `uv run python -m gatekeeper.metrics data/runs/final-<setup>.jsonl` for each setup matches the
   Supabase rows (anon REST GET, 4 rows), and every final file has 60 records.
4. In the worktree: merge `main` into the branch, then `uv run python -m gatekeeper.export_traces` (refuses unless
   all 4 final files are complete) -> 240 files in `web/data/traces/`, featured list built by the rule.
5. `npm run build` with `SUPABASE_URL` / `SUPABASE_ANON_KEY` set: fails if there are not exactly 4 rows or any
   practice data is used. Then by eye in `npm run start`: hero number and sentence, chart dots against the table,
   recommended setup = the rule's answer (the test prints it), every featured replay jumps to its human moments,
   report prints to one page (Chrome print preview, A4 and Letter), 360 px, keyboard, reduced motion, dark mode.
6. Write the result in NOTES.md, decisions in DECISIONS.md (G22), update ARCHITECTURE.md and GLOSSARY.md.
7. Push, merge the PR on GitHub, close #9, remove the worktree (`git worktree remove ..\Gatekeeper-site`).
8. #10 next: Vercel project with root `web/`, the two env vars, build; a re-publish of results needs a redeploy.
9. Post idea for Friday: "I fixed the rule for the recommended setup before I saw the results."
