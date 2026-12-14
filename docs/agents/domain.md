# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.
Single-context repo. The glossary and decisions live in `learn/` (the project's learning system), not at the root.

## Before exploring, read these

- **`learn/GLOSSARY.md`**: domain terms (task, trial, review setup, human load, pass^k, ...).
- **`learn/DECISIONS.md`**: the decision log (G1, G2, ...), this repo's ADRs. Read the ones that touch the area you're about to work in.
- **`docs/DESIGN-BRIEF.md`**: for any front-end work.

If any of these files don't exist, **proceed silently**. Don't flag their absence; don't suggest creating them upfront.

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the term as defined in `learn/GLOSSARY.md`. Don't drift to synonyms the glossary explicitly avoids.

If the concept you need isn't in the glossary yet, that's a signal: either you're inventing language the project doesn't use (reconsider) or there's a real gap (add it to the glossary).

## Flag decision conflicts

If your output contradicts a decision in `learn/DECISIONS.md`, surface it explicitly rather than silently overriding:

> _Contradicts G6 (four review setups), but worth reopening because…_

New decisions are appended to `learn/DECISIONS.md` as the next G-number, in its existing format.
