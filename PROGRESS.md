# Progress

## Chunk: Setup (14 Dec 2026)

## State
- `uv run pytest -q` 5 passed. `uv run python -m gatekeeper.check`: **5 OK, 0 missing, 0 failed**
  (NIM nemotron, Gemini 3.5 Flash-Lite, Groq gpt-oss-120b, Supabase Postgres 17.12, tau2 50 tasks / 14 tools).
- Cerebras swapped for NVIDIA NIM in llm.py, check.py, MODELS.md, SETUP.md, .env.example (G12).
- Supabase fix: DB password had `@`; percent-encoded it in `.env`. Region is Tokyo, not Mumbai (NOTES.md).
- No agent code yet. Docs: SETUP.md, MODELS.md, NOTES.md, learn/ (DECISIONS G1-G12, ARCHITECTURE, GLOSSARY).

## His to-dos (SETUP.md has every click)
- [x] 1. NVIDIA NIM key
- [x] 2. AI Studio `gatekeeper` project, Free tier: Flash-Lite 15 RPM / 250K TPM / 500 RPD. New key in .env, check OK
- [x] 3. Groq key
- [x] 4. Supabase
- [x] 5. Render account
- [x] 6. Vercel account
- [x] 7. GitHub repo `gatekeeper` (private, empty, not pushed)
- [x] 8. check passes

## Open questions for him
1. Resolved 14 Dec: Gemini key replaced with one from the free `gatekeeper` project; check 5 OK.
2. NIM limits: not shown on build.nvidia.com. Keep 40 req/min (NOTES) and let the pilot's 429s tell us.
Answered 14 Dec: G1-G12 ok; tau2 split as is; Supabase stays Tokyo (G13).

## Read on resume
- PROGRESS.md
- learn/DECISIONS.md
- MODELS.md

## Next step
His workflow (Matt Pocock's): grill (done, D46-D55) -> he runs `/to-spec` -> `/to-tickets` -> implement ticket
by ticket. Claude does not write the spec or tickets unless asked; it implements.
1. Done 14 Dec: Claude created PRIVATE repo ShreyasReddy77/gatekeeper, git init (main), remote origin, 5 triage
   labels; skills setup complete (docs/agents/*.md, CLAUDE.md block). Nothing committed or pushed yet.
2. Done 14 Dec: spec filed as issue #1 (ready-for-agent). Test seams he approved: agent graph (main,
   fake model), metrics (pure function on trial records), live API over HTTP. Pilot gate is first; nothing
   else before it passes.
   Done 14 Dec: `CODING_STANDARDS.md` written (from Insider/JOB-DONE + Lauren Tan + Karpathy; adds E eval
   integrity, H human-in-the-loop safety, F front end, O ticket report). Linked from CLAUDE.md.
   Done 14 Dec: ruff + mypy (strict) added and passing; .gitattributes (LF), README; first commit pushed to main.
3. `/to-tickets`, then implement. Per ticket: plan saved, build, docs updated (D54: no quizzes during build).
