# Architecture

Planned shape (14 Dec 2026, setup only; built so far: `llm.py`, `bridge.py`, `pilot.py` and the tau2 data).

```mermaid
flowchart LR
    subgraph Live["Live demo"]
        UI["Next.js + Tailwind<br/>(Vercel)"]
        API["FastAPI + LangGraph agent<br/>(Docker on Render)"]
        MCP["FastMCP server<br/>(airline tools)"]
        DB[("Supabase Postgres<br/>checkpoints, approvals,<br/>results; Realtime, RLS")]
        UI -->|chat, approve/reject| API
        API -->|tool calls| MCP
        API <-->|pause/resume, approvals| DB
        DB -->|Realtime: new approval| UI
        UI -->|read results| DB
    end
    subgraph Eval["Eval (local)"]
        RUN["tau2 runner<br/>(customer simulator, scorer)"]
        GRAPH["same agent graph<br/>+ ideal reviewer"]
        RUN --> GRAPH
        GRAPH -->|results| DB
    end
    API --> LLM["llm.py gateway<br/>(NVIDIA NIM / Gemini / Groq,<br/>cache, pacing, $0 cap)"]
    GRAPH --> LLM
    API -.->|traces| PHX["Arize Phoenix<br/>(self-hosted)"]
    GRAPH -.->|traces| PHX
```

- **Next.js on Vercel:** the 5 pages; the approvals inbox updates live through Supabase Realtime.
- **FastAPI + LangGraph on Render:** runs the agent; a write action under review pauses the graph (interrupt)
  until a human answers.
- **FastMCP server:** the 14 tau2 airline tools behind MCP, as a real airline's systems would be.
- **Supabase:** LangGraph checkpoints (a paused conversation survives restarts), the approvals table, result
  tables for the dashboard; RLS lets the public key read only demo data.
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
- **Phoenix:** traces of every step, for the trace review (G7).
