# Architecture

Planned shape (updated 16 Dec 2026; built so far: `llm.py`, `bridge.py`, `pilot.py`, `agent.py`, `eval.py`, `metrics.py`, `tracing.py`, `final.py`, `export_traces.py`, `sql/results.sql`, the `web/` site and the tau2 data).

```mermaid
flowchart LR
    subgraph Eval["Eval (local)"]
        RUN["tau2 runner<br/>(customer simulator, scorer)"]
        GRAPH["agent graph<br/>propose -> policy check -> review gate<br/>-> ideal / AI reviewer"]
        RUN --> GRAPH
    end
    GRAPH --> LLM["llm.py gateway<br/>(NVIDIA NIM / Gemini / Groq,<br/>cache, pacing, $0 cap)"]
    GRAPH -->|results| DB[("Supabase Postgres<br/>result tables, RLS")]
    GRAPH -->|conversation files| EXP["export_traces<br/>slim JSON per conversation"]
    UI["Next.js + Tailwind<br/>static result pages (Vercel)"] -->|"read results at build time"| DB
    EXP -->|"web/data/traces (committed)"| UI
    GRAPH -.->|"spans (eval --trace)"| PHX["Arize Phoenix<br/>(local, one session per conversation)"]
    LLM -.->|model-call spans| PHX
```

Dropped 15 Dec (G16, D56): the live FastAPI backend, MCP server, Postgres checkpoints and the Live page.

- **Next.js on Vercel (`web/`, ticket #9, live since #10 at https://gatekeeper-mauve-theta.vercel.app):** every
  push to `main` rebuilds it (G26). Four static pages built once: Home (hero number, 4-setup chart),
  Results (table with 95% intervals), Trace replay (step rail, <kbd>H</kbd> jumps to the next human moment) and
  the Deployment report (prints to one page). `lib/data.ts` reads Supabase at build time (or practice rows with
  `GATEKEEPER_PRACTICE=1`, under a banner) and checks the rows; `lib/recommend.ts` holds the recommendation rule
  fixed before the results (G22).
- **export_traces.py (built, ticket #9):** turns the final run's conversation files into one slim JSON file per
  conversation plus an index with the featured ones; refuses unless all 4 setups are complete.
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
  Before any review, a policy check (`baggage_error`, G19) blocks a bag update whose paid bags break the policy's
  allowance table; the agent gets the reason as the tool result, in every setup.
- **eval.py (built, tickets #3, #5):** runs tasks x k trials under one setup through tau2's runner and scorer and
  writes one trial record per conversation to `data/runs/<run>.jsonl` and tau2's full conversations (messages and
  scorer detail) to `<run>.conversations.jsonl` (never overwritten). `--trace` sends the run to Phoenix.
- **metrics.py (built, ticket #3):** a pure function from trial records to pass^1, pass^k, tool accuracy, human load, mistakes
  stopped / let through, correct actions denied, escalation rate, tokens,
  cost and time per conversation (model time, each call's first latency even when replayed), and a 95% bootstrap
  interval over tasks for pass^k (`pass_hat_ci`, ticket #6); re-runnable offline on any records file.
- **final.py (built, ticket #6):** the final measured run: refuses if a test task is in an earlier run's files,
  runs 20 test tasks x k=3 per setup (waits 10 min on a busy NIM and resumes), skips setups already saved, and
  upserts one row per setup to Supabase `setup_results` (`sql/results.sql`: anon SELECT only, RLS on).
- **tracing.py (built, ticket #5):** sets up OpenTelemetry to send spans to a local Phoenix, with OpenInference's
  LangChain instrumentor for the graph and node spans. Each agent turn and customer turn is a root span (a trace)
  tagged with the conversation's session id (`task 12 seed 361454`). Inside: model-call spans from `llm.complete`
  (cached calls too), an approval span per review in `agent.py`, and a tool span per action tau2 ran, made when its
  result reaches the next agent turn (G5, G20).
- **Phoenix:** `uvx --from arize-phoenix phoenix serve`, http://localhost:6006; one project per run, for the trace
  review (G7).
