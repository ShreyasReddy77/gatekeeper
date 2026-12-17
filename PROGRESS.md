# Progress

## Chunk: #11 Ship gate docs, branch slice-08-ship-gate (pushed)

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
000. #11 (17 Dec): plan saved in learn/plans/slice-08.md, his ok 17 Dec; video = YES, after the docs, as its
   own step (brag@brag installed, not enabled; follow its SKILL.md at
   ~/.claude/plugins/cache/brag/brag/0.6.0/skills/brag-slim/ directly, no restart). Six docs WRITTEN + G27 + glossary
   (docs/screenshot.png + chart.png from live site). Committed 98ad99a. Context hit WRAP UP
   before the review. NEXT (after resume): run `mattpocock-skills:code-review` on branch slice-08-ship-gate since
   77355ce (spec = issue #11), fix findings, open PR + merge, tick #11's 4 criteria + close it, then tell him: make
   the repo public (Settings > Danger zone), record the video (docs/VIDEO-SHOT-LIST.md), Friday post. Then the
   /brag-slim launch video as its own chunk (his yes, 17 Dec).
00. slice-06c (his ok 17 Dec: footer = name "Shreyas Reddy" linked to github.com/ShreyasReddy77 only; voice "I")
   MERGED: Home question headline + why + labelled "0 of 14" + "What I'd deploy", footer, Results h1, Replay line,
   metadata, DESIGN-BRIEF hero, G25. Browser check PASS (1280: label + number above the fold; 390/360 no h-scroll;
   Report 1 page A4 + Letter). Polish merged too (his ask): mobile headline 28px + balanced, "0 of 14" on the first screen at 360x740/390x844; facts list heading "How it was tested".
   NEXT: he looks at http://127.0.0.1:8765, then #10.
0a. slice-06b (his ok, 17 Dec) MERGED: rule v2 in web/lib/recommend.ts
   (`recommend` = first rule among 0-let-through setups, `recommendBeforeResults` = old rule), hero "0 of 14",
   Results/Report say what the old rule picked, chart subtitle line. Tests 6/6, tsc, lint, build OK; browser
   checked Home 390/1280, Results 1280, Report prints 1 page (Letter). G24 + NOTES written.
   Review fixes (1)-(13) DONE + browser check PASS 17 Dec (Home 390/1280/360, Results, Report 1 page A4 + Letter;
   Letter is tight: 12 px spare, anything added to the report spills to 2 pages). PR merged to main.
   NEXT: he looks at the site (http://127.0.0.1:8765 serves web/out; scratchpad serve_out.py copy in cf043c43...).
   Then #11 adds a /brag-slim launch video in the README (enable brag@brag in .claude/settings.json; he restarts).
0. #10 DONE 17 Dec: live at https://gatekeeper-mauve-theta.vercel.app, checked (all pass, no bugs), G26, closed.
   Repo still PRIVATE: make it public at #11 (his click). New results need a Vercel redeploy.
2. #11 ship gate: README (one sentence + one real number + screenshot), video shot list, Design decisions + What
   didn't work, INTERVIEW.md (questions only), learn/STUDY-GUIDE.md. Friday post idea: "Review only money actions
   stopped none of the agent's 14 mistakes, because none of them involved money."
3. Optional, he decides: impeccable direction contract / finish review / DESIGN.md (skipped so far; hiring first).

## Read on resume
- PROGRESS.md, learn/plans/slice-08.md, learn/DECISIONS.md G27 (the review reads the docs itself)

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
