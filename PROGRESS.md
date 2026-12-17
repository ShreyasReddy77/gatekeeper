# Progress

## Chunk: DONE. Gatekeeper shipped 17 Dec 2026 (ship gate docs, site, launch video)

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
- Local static servers (8765, 3123) STOPPED 17 Dec on his ask. To look again: build in web/, serve `web/out`.

## For #10 (deploy, HIS steps)
- Vercel project root `web/`; env vars SUPABASE_URL and SUPABASE_ANON_KEY only (never GATEKEEPER_PRACTICE).
- SUPABASE_URL must be the BARE project URL `https://<id>.supabase.co`: the repo `.env` value ends in `/rest/v1/`
  and `lib/data.ts` adds `/rest/v1` itself (build fails otherwise).
- Local real build: in `web/`, `npm install`, then set both vars and `npm run build`. Serve `web/out` with a static
  server for checks (scratch `serve_out.py <out> <port>`, copy in session scratchpad a15cda22...).
- New results need a Vercel redeploy (build-time read).

## Next step
Gatekeeper is wrapped up (17 Dec). Left for HIM:
1. Make the repo public (GitHub Settings > Danger zone): it is still PRIVATE.
2. Friday post: "Review only money actions stopped none of the agent's 14 mistakes, because none of them involved
   money." Video for the post: brag-output/brag.mp4 (also in the README as a GitHub upload), caption in
   brag-output/share-copy.txt.
3. Learn the project (Ground Zero, G9/D54): `drill` here, using learn/STUDY-GUIDE.md, INTERVIEW.md (15 questions),
   learn/DECISIONS.md, learn/GLOSSARY.md, learn/ARCHITECTURE.md, learn/plans/slice-*.md.
4. Then project 2, Showcase (about 10-12 days, due about 5 Jan 2027).

Launch video (done 17 Dec): /brag-slim, 30.6 s, order what it is -> numbers -> what it does, voice only at the start
and end. Sources in brag-output/work (gitignored): video.html, capture.py, audio.py, vo2/. README embeds it as a
GitHub upload (his edit); docs/video.mp4 deleted. docs/VIDEO-SHOT-LIST.md left as written (he did not record one).
Optional, his call: impeccable direction contract / finish review / DESIGN.md (skipped; hiring first).

## Read on resume
- PROGRESS.md, learn/DECISIONS.md G27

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
