# Progress

## Chunk: #11 Ship gate docs (review + merge), then brag-slim video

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
1. #11 ship gate (17 Dec): docs written (98ad99a), reviewed with mattpocock-skills:code-review (Standards + Spec),
   fixes applied: "simulated human" wording, 21 stopped (not "all of them"), AI reviewer not "worse than no human",
   Python 3.12 only, runbook resume + infra-retry rows, live-demo cut reason (G16 time, G14 paid model), glossary
   trace link + recommended-setup rule. Skipped (judgement): duplicated results table across README/study guide.
   PR merged, #11 closed. HIS steps now: make the repo public (Settings > Danger zone), record the video
   (docs/VIDEO-SHOT-LIST.md), Friday post: "Review only money actions stopped none of the agent's 14 mistakes,
   because none of them involved money."
2. 17 Dec: /brag-slim video DONE with voice-over: brag-output/brag.mp4 (25.8 s, 1920x1080, 774 frames, -14 LUFS),
   brag.jpg poster, share-copy.txt, brag-plan.md; sources in brag-output/work (video.html on the site's compiled CSS,
   capture.py, audio.py, vo/ edge-tts en-US-AndrewNeural). He watches it; re-roll a scene/voice if he asks.
   v2 (17 Dec, his ask): reordered to what it is -> numbers -> what it does. brag.mp4 now 30.6 s, 918 frames,
   -14.5 LUFS, voice in work/vo2 (edge-tts --rate=+10%). v1 kept as brag-v1.mp4 (+ video-v1.html, audio-v1.py).
   Then (his ask): no music under intro (0-5.4 s) or outro (27.0 s on), voice only; gate in audio.py, video
   remuxed (frames unchanged). Previous mix kept as brag-v2-music.mp4. He said everything else is fine.
   Older plan below (full /brag with Kokoro) only if he still wants it.
   Launch video (17 Dec, his call): NO recorded video by him. brag@brag installed at project scope (.claude/settings.json, local only: .claude/ is gitignored;
   brag-output/ added to .gitignore, uncommitted). He invokes `/brag --voice` himself after a restart: full brag with
   Kokoro narration (local, free). Every spoken number from README. Then commit .gitignore, README link
   to the video (he posts it), drop the "record the video" step and docs/VIDEO-SHOT-LIST.md if he wants.
3. Optional, he decides: impeccable direction contract / finish review / DESIGN.md (skipped so far; hiring first).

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
