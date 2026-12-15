# Architecture

Planned shape (updated 15 Dec 2026; built so far: `llm.py`, `bridge.py`, `pilot.py`, `agent.py`, `eval.py`, `metrics.py` and the tau2 data).

```mermaid
flowchart LR
    subgraph Eval["Eval (local)"]
        RUN["tau2 runner<br/>(customer simulator, scorer)"]
        GRAPH["agent graph<br/>propose -> review gate<br/>-> ideal / AI reviewer"]
        RUN --> GRAPH
    end
    GRAPH --> LLM["llm.py gateway<br/>(NVIDIA NIM / Gemini / Groq,<br/>cache, pacing, $0 cap)"]
    GRAPH -->|results| DB[("Supabase Postgres<br/>result tables, RLS")]
    UI["Next.js + Tailwind<br/>result pages (Vercel)"] -->|read results| DB
    GRAPH -.->|traces| PHX["Arize Phoenix<br/>(self-hosted)"]
```

Dropped 15 Dec (G16, D56): the live FastAPI backend, MCP server, Postgres checkpoints and the Live page.

- **Next.js on Vercel:** the result pages (Home, Results, Trace replay, Deployment report), read-only.
- **Supabase:** result tables for the pages; RLS lets the public key read them and nothing else.
- **tau2 runner:** plays the customer and scores each conversation; it drives the same agent graph, with the
  ideal reviewer standing in for the human, so scores compare with the leaderboard.
- **llm.py:** the one door for every model call: cache (with trial number), per-minute pacing, retry, daily-quota
  stop, $0 budget cap, call log in SQLite (`data/cache/gatekeeper.db`).
- **bridge.py (built, ticket #2):** plugs the gateway into tau2: `GatewayAgent` and `GatewayUser` replace only
  the one method that asks a model for the next message, so tau2 still runs the conversation, tools and scorer.
  It cleans tau2's messages for strict providers and sends back each tool call's provider data (Gemini's
  thought signature).
- **pilot.py (built, ticket #2):** runs 3 practice tasks per candidate model, reports calls, tokens, retries and
  tool-call reliability, and projects the full eval against each provider's daily quota (G14).
- **agent.py (built, tickets #3, #4):** the agent graph, `propose -> review`, run once per agent turn inside
  `GatewayAgent`. `propose` asks the model; in `review` the review gate (`needs_review`) picks the actions the
  setup sends to a reviewer: the ideal reviewer (gold actions), or the AI reviewer (Gemini, through the gateway),
  whose escalations go to the ideal reviewer. A denied action never reaches tau2: the agent gets a "denied"
  tool result and proposes again, at most 3 times per turn. Every proposed write the ideal reviewer would deny is
  flagged as a mistake. Proposals, reviews, mistakes and model calls are saved on the reply for the records (G17).
- **eval.py (built, ticket #3):** runs tasks x k trials under one setup through tau2's runner and scorer and
  writes one trial record per conversation to `data/runs/<run>.jsonl` (never overwritten).
- **metrics.py (built, ticket #3):** a pure function from trial records to pass^1, pass^k, tool accuracy, human load, mistakes
  stopped / let through, escalation rate, tokens,
  cost and time per conversation; re-runnable offline on any records file.
- **Phoenix:** traces of every step, for the trace review (G7).
