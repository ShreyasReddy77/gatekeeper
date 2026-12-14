# Gatekeeper

A support agent for an airline that measures where a human reviewer should sit: no human, review every
write action, review only money actions, or an AI reviewer that calls a human when unsure. Real public
benchmark (tau2-bench airline, MIT licence), fictional airline.

**Status:** setup done, no agent yet. The pilot comes first (spec: issue #1). No results yet, so no numbers here.

## Run it

Windows PowerShell, Python 3.12 or 3.13, [uv](https://docs.astral.sh/uv/).

```powershell
uv sync
Copy-Item .env.example .env   # then fill in the keys; SETUP.md says where each comes from
uv run python -m gatekeeper.check
```

## Checks

```powershell
uv run ruff check
uv run ruff format --check
uv run mypy src tests
uv run pytest -q
```

## Where things are

- `CODING_STANDARDS.md`: how code is written and proven here.
- `learn/`: decisions (G-numbered), glossary, architecture.
- `MODELS.md`: the free models and their limits. `NOTES.md`: what was tried and what did not work.
- `data/tau2/`: tau2-bench's airline data, copied from commit d922290 (MIT, `data/tau2/LICENSE-tau2-bench`).
