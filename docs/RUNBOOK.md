# Runbook

How to run Gatekeeper, put new results online, and recover when something stops. Windows PowerShell, from
`C:\Gatekeeper`. Keys and accounts: `SETUP.md`.

## What runs where

| Part | Where | State it keeps |
|---|---|---|
| Eval (agent, simulator, reviewers) | This laptop | Model cache + call log `data/cache/gatekeeper.db`; records `data/runs/*.jsonl` (committed) |
| Results table | Supabase free tier (Tokyo), table `setup_results` | One row per setup; the public key can only read it |
| Site | Vercel Hobby, built from `web/` on every push to `main` | Static files; reads Supabase once per build |
| Traces | Arize Phoenix on this laptop (`uvx --from arize-phoenix phoenix serve`, http://localhost:6006) | Only with `--trace` |

## Daily checks

```powershell
uv run python -m gatekeeper.check    # one tiny call per model + Supabase + tau2 data; each line OK / MISSING / FAIL
uv run ruff check; uv run ruff format --check; uv run mypy src tests; uv run pytest -q
```

## Run the eval

Practice tasks (train split) under one setup:

```powershell
uv run python -m gatekeeper.eval --run <name> --setup "review every write action" --split train --tasks 12 15 17 -k 3
```

- Setups: `no human`, `review every write action`, `review only money actions`, `AI reviewer`.
- `--split` has no default on purpose: test tasks belong to the final run only.
- If a run stopped (exit code 1), run the same command again: done calls replay from the cache. A finished run's file
  is never overwritten; to replay it, use a new `--run` name (0 new calls).
- Add `--trace` to send the run to Phoenix (start Phoenix first).

Recompute metrics from any records file, offline: `uv run python -m gatekeeper.metrics data/runs/<name>.jsonl`.

## The final run (20 test tasks x k=3 x 4 setups)

```powershell
Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','scripts\run_final.ps1'
```

- Progress: `data\cache\final.log`; latest state in one line: `data\cache\final-status.txt`; a Windows notification
  when it finishes or stops.
- It refuses to start if any earlier run touched a test task (a clean test). Each finished setup is saved as
  `data/runs/final-<setup>.jsonl` and never runs again; at the end it upserts one row per setup to Supabase.
- Last time: about 33 hours unattended, 240 conversations, about 35 busy-queue waits and 3 connection failures, all
  recovered by the run itself.

## When something stops

| Symptom | Cause | What to do |
|---|---|---|
| "Provider busy: waiting 10 min" in the log | NIM free queue full (503/504, or 429 after every retry) | Nothing: it resumes from the cache by itself |
| Exit code 3, status "daily quota used" | A provider's daily quota (Gemini 500/day) | Nothing if started with `run_final.ps1`: it waits an hour and restarts. By hand: run the same command later |
| "conversations ended in infrastructure_error: waiting 10 min" | tau2 turned a timeout or dropped connection into an errored conversation | Nothing at first: it retries twice, 10 min apart. If errors remain after the 3rd try it stops and saves nothing (notification "final run stopped"): start it again later |
| Laptop slept, process killed, power cut | | Start the same command again. Done calls replay from the cache; finished setups are skipped |
| A provider returns the same error after a code fix | The cache replays a reply stored before the fix | Delete those rows from `data/cache/gatekeeper.db` (see NOTES, 14 Dec run 4), then re-run |
| "Test tasks were used before the final run" | A test task id appears in an earlier run's files | Do not delete the evidence; the test is no longer clean. Decide with the decision log before going on |
| `gatekeeper.check` says FAIL for Supabase | Free project paused after 7 days idle, or a password with `@` not percent-encoded | Dashboard > project > **Restore project**; in `.env` write `@` as `%40` |

## Put new results online

The site reads Supabase only while it builds.

1. Results are in Supabase (the final run upserts them).
2. Export the replays: `uv run python -m gatekeeper.export_traces` (refuses unless all 4 setups are 20 tasks x k=3),
   commit `web/data/traces/`, push to `main`. Vercel rebuilds by itself.
3. Results changed but no files did: Vercel > **Deployments** > newest > **...** > **Redeploy**.

Vercel needs exactly two variables: `SUPABASE_URL` (bare `https://<id>.supabase.co`, no `/rest/v1/`; the site adds
it) and `SUPABASE_ANON_KEY`. Never the service-role key or `GATEKEEPER_PRACTICE`.

## When the site build fails

| Error | Cause | What to do |
|---|---|---|
| `Supabase setup_results: HTTP ...` | Wrong variable, or Supabase paused | Check the two variables; then restore the project and **Redeploy**. The last good deploy stays live meanwhile |
| `Set SUPABASE_URL and SUPABASE_ANON_KEY, ...` | A variable is missing | Add both on Vercel, **Redeploy** |
| `Expected 4 result rows` / `Result row ...: ... is not a number` | Supabase table incomplete or changed | Re-run `gatekeeper.final` (finished setups only re-upsert their rows, no model calls) |
| `web/data/traces holds practice traces; rerun export_traces.` | Practice replays committed in place of the final ones | `uv run python -m gatekeeper.export_traces`, commit, push |

Build it locally to see the error: in `web/`, `npm install`, set both variables, `npm run build`, then serve `web/out`
with any static server.
