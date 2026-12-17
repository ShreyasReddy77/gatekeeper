# Progress

## Chunk: Ticket #9 result pages, session 3 of 3 (Report, checks, review, docs) while the #6 final run goes on
- #6 built, reviewed, merged 15 Dec (G21); the run itself is still going (below).
- #9 is built in a git worktree `C:\Gatekeeper-site`, branch `ticket-9-result-pages` (made 16 Dec from main
  970820d), so `C:\Gatekeeper` (main) never changes while the run goes. PROGRESS.md lives only here in
  `C:\Gatekeeper` (uncommitted until the run ends).
- Plan `learn/plans/slice-06.md`: he started `/implement #9` on 16 Dec = ok on the plan with all "Chosen" answers.
- Done 16 Dec, commit dd13139 (not pushed): `gatekeeper.export_traces` (+3 pytest; `--practice` run: 18 traces,
  2 featured, web/data/practice-results.json), `web/` Next 16.5.2 + Tailwind 4.3 scaffold, `output: "export"`,
  tokens in `web/app/globals.css` (dark via prefers-color-scheme, no toggle), `web/lib/data.ts` (Supabase at build
  or practice rows with GATEKEEPER_PRACTICE=1, rows checked at the edge), `web/lib/recommend.ts` + 3 node tests
  (`npm test`). 44 pytest pass, ruff/mypy clean.
- Done 16 Dec, commit 2c9601b (not pushed), session 1 complete: layout (fonts via next/font, nav Results/Replay/Report,
  footer, practice banner), `lib/format.ts` (pct, clicksPer100), Home (`app/page.tsx` + client
  `components/SetupChart.tsx`: ResizeObserver width, viewBox fallback so no overflow before hydration, same-point
  setups share one dot, Pareto line, numbers + list under 560 px), `/results` (table, cards <480 px). Reveal-line
  is now a clip-path wipe (dashes survive). Build/typecheck/lint/test clean; checked by headless Edge screenshots at
  1280/360/390/600, reduced motion. Next 16 docs: `web/node_modules/next/dist/docs/`.
- 16 Dec: browser check with Vercel `agent-browser` CLI (installed globally; his preferred browser tool, run the
  check in a sub-agent). 11 checks: no console errors; fixed in 11aa113 (label halo over the dashed line, CI no wrap
  + muted, focus ring in @layer base, dot inset from y axis). Left (low): no scroll hint on the 480-760 px table;
  3-setup tooltip (~410 px tall) does not flip below the dot on short landscape screens. Recheck both in session 3.
- Done 16 Dec, commit 623f9a7 (not pushed), session 2 complete: Trace replay. `export_traces` keeps a tool result's
  call id. `web/lib/replay.ts` (`railNodes`: a review is its own node before the message it gated, tool results fold
  under their call; `humanMoments`, `nextMoment` wraps) + 2 node tests. `lib/data.ts` getTraceIndex (refuses
  practice/final mismatch) + getTrace. `/replay` index, `/replay/[id]` (generateStaticParams, dynamicParams=false),
  `components/TracePlayer.tsx` (rail, review body opens when reached, sticky 56px bar, range scrubber + amber ticks,
  H fast-plays at 60 ms, arrows, aria-live). `kbd` chip hidden on hover:none; `.eyebrow` moved into @layer components
  so colour utilities override it. agent-browser check: 9/9 pass (console, H jumps + wrap, ticks within 1 px of the
  thumb, play/pause, 360/390 no h-scroll, keyboard, reduced motion, dark, index); fixed the counter width.
  Deviation from plan: NO `motion` dependency; CSS transitions do it. Record in DECISIONS (G22) in session 3.
  Left (low, by brief): future review nodes at 40% opacity are faint in light mode.
- Done 16 Dec, commit 9ee13d6 (not pushed), session 3 part 1: `/report` (68ch on screen, full width in print),
  `components/PrintButton.tsx` (window.print), print CSS: `@page` margin 14mm, 12px root in print, nav and button
  hidden, dark tokens now `@media screen and (prefers-color-scheme: dark)` so print is always light. Checked by PDF:
  1 page at A4 and Letter (practice data). Caveats list: k, tasks, ideal reviewer = ceiling, substring, simulator
  3 of 5 (practice), fictional airline.
- Done 16 Dec, commit eec734c (not pushed): docs G22 (incl. no-motion, print light, A4+Letter), ARCHITECTURE
  (web/ + export_traces in diagram), GLOSSARY (+7 site terms).
- 16 Dec: code review (Standards + Spec) and browser check done. Fixed (uncommitted until recheck passes):
  report caveat no longer hard-codes "3 of 5"; featured replay cards neutral (amber = human only); Results rule
  wording "not below the lower bound"; 2 font weights (400/600) on Results/Report; sticky first column + "scroll
  sideways" hint on both tables; chart tooltip flips below the dot when no room above (useLayoutEffect);
  export_traces refuses a final run without conversations and practice traces with test tasks (+2 pytest, test
  renamed); `pct` digits param, `start` script removed; banner says "practice tasks"; G22 + 2 glossary terms.
  All checks pass (46 pytest, ruff, mypy, 5 node tests, lint, tsc, build; report 1 page Letter).
  Skipped on purpose: 14px captions (brief allows Small 14/20), duplicate-code judgement calls, "$0.00" line.
  Recheck passed (tooltip flips at 800x400 and 740x360, hints, sticky in light/dark, no console errors).
  Committed 4ebc069 and PUSHED branch `ticket-9-result-pages` (no PR yet). #9 session 3 COMPLETE.
  Known low: the 3-setup tooltip (~410 px) is taller than a 360-400 px landscape screen, so it needs a scroll.
- Serve the static build: `python -I <scratchpad>\serve_out.py C:\Gatekeeper-site\web\out 3123` (scratch script,
  clean URLs; copy in this session's scratchpad 4073219c...).
- Check tip: headless Edge `--window-size` below ~500 is not a true phone width; use iframes in a scratch page.
  Static `out/` served by python shows a dir listing for /results (results/ folder exists); Vercel is fine.

## Open: site redesign grilling (16 Dec, /grill-with-docs)
He looked at the site (localhost:3123): "didn't like the UI and colors, the font is ok" (fonts stay: Instrument
Serif, Inter, JetBrains Mono). Round 1 answers: Q1 yes = show 3 directions of the real Home page to react to.
Q2 colours: "warm, eye-catching but not too noisy, clean and aesthetic, not dull". Q3 refs:
inspora.design/websites?website=typesafe-ai and ?website=primora (sub-agent capturing them, screenshots in this
session's scratchpad refs/). Q4 NO: drop "one colour = a human is needed" (ask in round 2 what he means).
Q5 yes: half a day, now; update docs/DESIGN-BRIEF.md first.
Refs captured: typesafe.ai (loud salmon #F386A1 bands, square corners, mono window-title labels, crop marks,
huge grotesk stats) and primora.xyz (warm near-black #100E11, hairline grid with coloured dots, serif heads + mono
eyebrows, coral #F96D57 + violet #8827DD only). Round 2 answers (all yes): human moments stay marked, but their
accent colour may be used elsewhere too; build 3 Home variants A warm dark (Primora), B light + one salmon band
(TypeSafe, toned down), C warm light with Primora grid + coral/violet; one fixed theme, no auto dark, print light.
16 Dec (session after restart): impeccable installed (4.13.16) and used. He confirmed the recap and a PRODUCT.md
draft (written: C:\Gatekeeper-site\PRODUCT.md; impeccable needs it). "Feels wrong" answers: generic AI template,
too plain, hard-to-read numbers (too loud was NOT picked). Code-first, no generated images (OpenAI key = money).
Directions pinned by him, so no concept-seed roll. BUILT on scratch branch `design-variants` (from
ticket-9-result-pages), commit 43e4fb7: `/preview/a` (warm near-black, hairline frame + coral/violet corner
squares, mono facts sheet, coral button), `/preview/b` (full-bleed salmon #F2AAA3 band, crop marks, Inter 600 hero
number, square buttons, chart in a mono-titled window), `/preview/c` (warm grid background 96px, serif number with
coral italic %, violet pill button + violet recommended dot). Tokens per variant via `:root:has([data-variant])`
in `web/app/preview/variants.css`; shared data/copy `web/app/preview/shared.tsx`. Build/tsc/lint clean.
Screenshots 1280 + 390: this session's scratchpad `shots/a|b|c` (5f871c2f...). 16 Dec: he PICKED A ("its final i
like it"). DONE: commit ffec197, PUSHED (ticket-9-result-pages); branch design-variants deleted. One fixed warm-dark
theme + print light tokens, amber-* renamed human-*, `components/Frame.tsx` on all 5 pages, Home = variant A, square
corners. Docs: DESIGN-BRIEF s1/s3/s8, G23, GLOSSARY. Browser check (agent-browser): console, no h-scroll, contrast,
trace player, report 1 Letter page light all PASS; fixed right corner squares (left-full), kbd square, human ring.
Left on purpose: Play button cream (coral = human there), deny rose #F2708A close to coral (word + mark carry it),
chart note crossed by the dashed line at 390 px (halo already). Impeccable contract/DESIGN.md skipped. Then: impeccable direction contract (surface brief) + apply to all pages on ticket-9 branch, finish review
(impeccable-finish-reviewer), DESIGN.md via documenter, then DESIGN-BRIEF + G23 (supersedes "amber means one
thing", DECISIONS ~l.62 and G22 note) + GLOSSARY "Human moment". Delete branch design-variants after.

## Next step
0. 17 Dec: final run FINISHED 06:01, checked: 4 setups x 60 conversations, all user_stop, no error rows, 4 rows
   in Supabase. pass^1/pass^3: no human 0.667/0.450, money-only 0.667/0.450 (load 0.08), every write
   0.717/0.550 (load 1.10, stopped 21, let through 0), AI reviewer 0.650/0.450 (stopped 1, let 14, denied 3).
   Next: step 2 below. (Old notes:) Final run ran unattended since 15 Dec 20:47 via `scripts/run_final.ps1` (hidden; survives a session clear,
   not a reboot). It restarts itself 1 h after a daily-quota stop (exit 3) and shows a Windows notification when it
   finishes or fails. State: `data/cache/final-status.txt`; progress `data/cache/final.log`, errors `final.err.log`.
   On resume: read final-status.txt. "running"/"daily quota used": nothing to do. "stopped": read final.err.log.
   Restart if needed: `Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy',
   'Bypass','-File','scripts\run_final.ps1'` (finished setups and cached calls are kept).
   Check 16 Dec 14:46: alive, setup 1 at 48/60, avg reward 0.70; task 22.2 hit a connection error (retried at the
   end of the setup, INFRA_TRIES=3). NIM slow: ~20-40 new calls/h at ~50 s each, ~1.5-2.75
   conversations/h. Check 16 Dec 19:36: alive, setup 1 at 55/60 (task 37 trial 3 running), avg 0.67, 22 provider-busy
   waits so far, ~1.4 conversations/h since 14:46. Setups 2-4 replay no human's cache (practice: 0-21 new calls per 9 conversations), so they
   should go much faster; finish likely 17-19 Dec.
1. #9 build is done (3 sessions). Nothing more until the final run ends. Optional while waiting: open the PR
   as draft (merge only after "After the run" step 4).
   Build with `$env:GATEKEEPER_PRACTICE='1'; npm run build`.
   Rules while the run goes: plan section "Rules while the final run is going".
2. After the run: the plan's "After the run: integration checklist" (includes closing #6 with numbers in NOTES).

## Laptop power (15 Dec, his request)
- Sleep on AC set to Never for long runs (was 10 min). When the project ships, restore:
  `powercfg /change standby-timeout-ac 10`.
- Lid close on AC set to "do nothing" (15 Dec, for the final run; was hidden/default sleep). Restore when shipped:
  `powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 1; powercfg /setactive SCHEME_CURRENT`.
- Phoenix stopped 15 Dec (the final run does not trace). Start it again only for `eval --trace`.
- Laptop ran low on memory once during a run (15 Dec); Phoenix server adds memory: keep other apps closed.

## Read on resume
- PROGRESS.md, C:\Gatekeeper-site\learn\plans\slice-06.md (section "After the run: integration checklist")

## Done tickets (details in NOTES, DECISIONS, git log)
- #5 trace review + fix (15 Dec, PR #15): taxonomy 5 failures in 15 (3 simulator); bag policy check 10/15 -> 11/15.
- #2 pilot gate (14 Dec, PR #12): agent = kimi-k3.1-pro on NIM (G14), 2 of 3 practice tasks; NIM backoff 15-120 s.
- #3 agent graph + eval, no human (14-15 Dec, PR #13): pass^1 0.556, pass^3 0 on train 12/15/17, k=3 (G15).
- #4 review setups (15 Dec, PR #14): review-all 0.778, no human 0.556, AI reviewer (Gemini) 0.444: approved both
  mistakes, denied a correct action (G17).
- G16 (15 Dec, D56): live backend (#7) and Live page dropped; #9 sets up the site, #10 deploys only the site.

## Ticket map
#5 Trace review + fix | #6 Final run + Supabase (#4,#5) | #9 Result pages | #10 Deploy, HUMAN | #11 Ship gate docs.
Per ticket: plan saved, build, review with `mattpocock-skills:code-review` (NOT the built-in one), docs updated
(D54: no quizzes during build).

## Workflow notes
- His workflow (Matt Pocock's): spec issue #1 -> tickets -> implement ticket by ticket. Claude implements, does not
  write spec or tickets unless asked. Eval runs: `uv run python -m gatekeeper.eval --run <name> --setup "<setup>"
  --split train --tasks ... -k N` (records never overwritten; a re-run replays the cache).
