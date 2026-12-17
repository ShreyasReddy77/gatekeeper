# Progress

## Chunk: #10 Deploy (SETUP.md steps for him, then check the live URL), then #11 Ship gate docs

## State (17 Dec 2026)
- Final run (#6) FINISHED 17 Dec 06:01, #6 closed (commit 2c36d00). 20 test tasks x k=3 per setup, 4 rows in
  Supabase, metrics re-checked = Supabase. Table + caveats in NOTES.md "Ticket #6: final run, result".
  | setup | pass^1 | pass^3 | load | stopped / let through | denied |
  | no human | 0.667 | 0.45 | 0 | 0 / 14 | 0 |
  | money only | 0.667 | 0.45 | 0.08 | 0 / 14 | 0 |
  | every write | 0.717 | 0.55 | 1.10 | 21 / 0 | 0 |
  | AI reviewer | 0.650 | 0.45 | 0 | 1 / 14 | 3 |
  All 95% intervals overlap (20 tasks). Money-only = no human: none of the 14 mistakes was a money action.
- #9 result pages MERGED (PR #17, fe29f00), #9 closed, worktree `C:\Gatekeeper-site` and its branch removed.
  Site built on real Supabase data: 246 static pages, 240 final traces + 3 featured. Rule recommends "no human"
  (Home hero "100% fewer human clicks"); tie with AI reviewer decided by SETUPS order (written in G22).
  Fixed after the browser check: chart labels of dots at about the same height go under their dot (1280 + 390 ok).
  Browser check (agent-browser) 8/8 after that fix: console, numbers, replay H, report 1 page A4+Letter light,
  360/390 no h-scroll, keyboard, reduced motion.
- 17 Dec: the known low chart issues are FIXED (SetupChart): winner note lifted clear of the dashed line on narrow
  charts, labels left of a dot sit above it, a shared dot's tooltip puts setups side by side (740x360: 166 px tall,
  fits). Checked 390/740x360/1280 screenshots, 360 no h-scroll. Left by design: H skips AI-reviewer denials.
- Local site for him to look at: build in web/, serve `web/out` on http://127.0.0.1:8765 (serve_out.py in scratchpad
  713f5dd6...).

## For #10 (deploy, HIS steps)
- Vercel project root `web/`; env vars SUPABASE_URL and SUPABASE_ANON_KEY only (never GATEKEEPER_PRACTICE).
- SUPABASE_URL must be the BARE project URL `https://<id>.supabase.co`: the repo `.env` value ends in `/rest/v1/`
  and `lib/data.ts` adds `/rest/v1` itself (build fails otherwise).
- Local real build: in `web/`, `npm install`, then set both vars and `npm run build`. Serve `web/out` with a static
  server for checks (scratch `serve_out.py <out> <port>`, copy in session scratchpad a15cda22...).
- New results need a Vercel redeploy (build-time read).

## Next step
0a. slice-06b (his ok, 17 Dec) BUILT on branch `slice-06b-headline` (not merged): rule v2 in web/lib/recommend.ts
   (`recommend` = first rule among 0-let-through setups, `recommendBeforeResults` = old rule), hero "0 of 14",
   Results/Report say what the old rule picked, chart subtitle line. Tests 6/6, tsc, lint, build OK; browser
   checked Home 390/1280, Results 1280, Report prints 1 page (Letter). G24 + NOTES written.
   Standards review DONE (fix these on resume): (1) drop "14" from recommend.ts docstring (V7); (2) UI says
   "wrong actions" - glossary terms are "mistakes stopped / let through" (L1), use them; (3) footnote + "none involved
   money" text duplicated in results/report: one shared helper; (4) export MONEY_ONLY + row() from recommend.ts
   instead of rows.find(...)!; (5) rename `first` -> beforeResultsPick, `money` -> moneyOnly; (6) report footnote as a
   JSX fragment like results; (7) page.tsx comment "most people would pick first" -> author's reasoning; (8) recommend()
   should throw a clear error if review-all ever lets a mistake through.
   Spec review DONE too (fix on resume): (9) v1 note must say WHY it changed (a rule that lets 14 mistakes through
   can't be defended for a support desk); (10) "had no mistakes condition" reads backwards -> "had no condition on
   mistakes"; (11) Home chart sentence drops the pass^3 half of the rule; say "the only setup that let none
   through" or state the full rule; (12) hero must say the reviewer is simulated/ideal (21/0 is by construction);
   (13) hero 14 vs 21: add "each setup is its own run". Then re-run both reviews quickly only if changes are big.
   NEXT: fix (1)-(13), rebuild + browser check (mattpocock-skills:code-review, `main` vs branch, spec learn/plans/slice-06b.md) -> fix ->
   PR + merge -> show him the site (local: build web/ with bare SUPABASE_URL, serve web/out with scratchpad
   serve_out.py on 8765, open in his browser). Then #10.
   Then #11 adds a /brag-slim launch video in the README (enable brag@brag in .claude/settings.json; he restarts).
0. #10 plan saved (learn/plans/slice-07.md), shown 17 Dec, WAITING for his ok. Open question: keep repo private
   until #11 then make public (recommended), or public now.
1. #10: write the Vercel steps into SETUP.md (he does the clicks/keys/push), wait for his live URL, then check every
   page on it, incl. 360 px (agent-browser in a sub-agent).
2. #11 ship gate: README (one sentence + one real number + screenshot), video shot list, Design decisions + What
   didn't work, INTERVIEW.md (questions only), learn/STUDY-GUIDE.md. Friday post idea: "Review only money actions
   stopped none of the agent's 14 mistakes, because none of them involved money."
3. Optional, he decides: impeccable direction contract / finish review / DESIGN.md (skipped so far; hiring first).

## Read on resume
- PROGRESS.md, NOTES.md section "Ticket #6: final run, result", learn/DECISIONS.md G22-G23

## Done tickets (details in NOTES, DECISIONS, git log)
- #2 pilot gate (14 Dec, PR #12): agent = kimi-k3.1-pro on NIM (G14).
- #3 agent graph + eval, no human (14-15 Dec, PR #13) (G15).
- #4 review setups (15 Dec, PR #14) (G17). #5 trace review + fix (15 Dec, PR #15) (G19).
- #6 final run (15-17 Dec, PR #16 + 2c36d00) (G21). #9 result pages (16-17 Dec, PR #17) (G22, G23).
- G16 (15 Dec, D56): live backend (#7) and Live page dropped; #10 deploys only the site.

## Ticket map
#10 Deploy, HUMAN | #11 Ship gate docs. Per ticket: plan saved, build, review with `mattpocock-skills:code-review`
(NOT the built-in one), docs updated (D54: no quizzes during build).

## Workflow notes
- His workflow (Matt Pocock's): spec issue #1 -> tickets -> implement ticket by ticket. Claude implements, does not
  write spec or tickets unless asked. Eval runs: `uv run python -m gatekeeper.eval --run <name> --setup "<setup>"
  --split train --tasks ... -k N` (records never overwritten; a re-run replays the cache).
