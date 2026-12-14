# Slice 02 - Agent graph and eval, no-human setup (#3)

**What:** the agent becomes a small LangGraph graph that tau2 calls for every agent turn. One command,
`uv run python -m gatekeeper.eval --tasks 12 15 17 -k 3`, runs practice tasks x k trials under the **no human**
setup, writes one trial record per conversation to `data/runs/<run>.jsonl`, and prints pass^1, pass^k, tool
accuracy, cost and time per conversation. Also: GitHub Actions (ruff, mypy, pytest) and two pilot fixes.
**Why:** every later setup (#4 reviews, #7 live approvals) plugs into this graph; every result page reads these
records. Agent = kimi-k3.1-pro (G14).

```mermaid
flowchart LR
    T["tau2 orchestrator<br/>(loop, tools, scorer)"] -->|"conversation so far"| G
    subgraph G["agent graph (LangGraph)"]
        P["propose<br/>model -> text or tool calls"] --> R["review<br/>setup decides each action"]
    end
    G -->|"assistant turn (approved calls only)"| T
    T -->|"reward + messages"| REC["trial record (.jsonl)"]
    REC --> M["metrics(records)<br/>pure function"]
```

**What LangGraph hides (and what this slice uses):**
- **State:** a typed dict passed between nodes; each node returns only the keys it changes. Used.
- **Nodes and edges:** `propose -> review -> end`. Used. Under no-human, review approves every action.
- **Checkpointer:** saves state after each node so a paused graph can resume later. Not needed yet (no-human never
  pauses); arrives with the first human approval (#4 / #7, Postgres checkpointer on Supabase).
- **interrupt / resume:** pauses a node until a human answers. Same: #4 / #7.

| Choice | Option | Good | Bad | Chosen? |
|---|---|---|---|---|
| Where the graph sits | Inside `GatewayAgent`: one graph run = one agent turn; tau2 keeps loop, tools, scorer | tau2's scorer stays untouched (E2); small | Graph never sees tool results directly, only via messages | **Yes** |
| | Graph owns the whole conversation and runs tools itself | "Pure" LangGraph agent | Re-implements tau2's orchestrator; scores stop being comparable | No |
| Trial identity in the cache key | tau2's per-trial seed (it calls `agent.set_seed(seed)`; seeds come from a fixed run seed) | Real, deterministic, distinct per trial; re-runs hit the cache | Changing tau2's run seed misses the whole cache; the 3 pilot conversations (trial 0) are re-run once | **Yes** |
| | Trial index 0..k-1 | Readable | tau2 never passes it to the agent; we would recompute its seed list (fragile) | No |
| Where trial records live | One JSONL file per run in `data/runs/` | Plain, diffable, metrics re-run offline; the static site can read it | No queries | **Yes** (Supabase in #6) |
| | SQLite table / Supabase now | Queryable | More code before anything needs it | No |
| pass^k formula | tau-bench's: per task C(c,k)/C(n,k), averaged | Same as the leaderboard; equals "all k correct" when n = k | One formula to explain | **Yes** |
| Review decisions out of the graph | Attached to the assistant message's `raw_data` (as the pilot does for cache hits) | tau2 saves them with the conversation, no side channel | Lives in tau2's message format | **Yes** |

**Pilot fixes in this slice:** the AI reviewer can no longer be the agent's own model; `choose_agent` keeps only
candidates whose plan fits the time budget (open item from #2).

**Acceptance run:** tasks 12, 15, 17 x k=3 = 9 kimi conversations, about 1.5-2 h, Rs 0. A second run must make 0
model calls. Tests: agent graph with a fake model (no-human runs every action, record complete); metrics on
hand-built records (pass^k counts only tasks correct in all k).
