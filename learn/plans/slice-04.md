# Slice 04 - Trace review: Phoenix tracing, failure taxonomy, one measured fix (#5)

**What:** every agent turn, model call, approval and tool call becomes a trace in a local Arize Phoenix
(`uvx --from arize-phoenix phoenix serve`, http://localhost:6006), one Phoenix *session* per conversation. Then read
the practice traces, sort the failures into types with counts (NOTES.md), make **one** fix for the most common
type and measure pass^1 / pass^3 before and after on the same practice tasks, no human, reported as it comes out.
**Why:** G14's risk: kimi passes about half the practice conversations. #6 should not spend 30-50 h measuring
review setups on a baseline we have not looked at. This is also the "how do you debug an agent" interview answer.

```mermaid
flowchart LR
    E["eval --trace"] --> G["agent turn = LangGraph run<br/>(auto spans: propose, review)"]
    G --> L["llm.complete<br/>LLM span: model, tokens, cached, cost"]
    G --> A["review node<br/>GUARDRAIL span per approval"]
    T["tau2 runs the tools"] -->|"results arrive next turn"| X["TOOL span per call<br/>args, result, error"]
    G & L & A & X -->|"OTLP over HTTP, batched"| P["Phoenix (local)<br/>session = task + seed"]
    E --> R["data/runs/run.jsonl + tau2 results<br/>(transcript + scorer detail)"]
    P & R --> N["failure taxonomy (NOTES) -> one fix -> before/after"]
```

**What the frameworks hide:** `phoenix.otel.register` sets up OpenTelemetry: spans are buffered and sent to
Phoenix in the background (we flush at the end or the last spans are lost). OpenInference's LangChain
instrumentor hooks LangGraph's callbacks and makes a span per graph run and per node. Phoenix stores traces in
its own SQLite file. Everything else (LLM, approval, tool spans) is ~40 lines we write and can explain.

| Choice | Option | Good | Bad | Chosen? |
|---|---|---|---|---|
| Model-call spans | One manual span inside `llm.complete` (the one model-call function) | Cached calls show too, so a free cache replay gives full traces | ~15 lines of attributes | **Yes** |
| | OpenInference's OpenAI auto-instrumentor | No code | Misses cached calls (no HTTP call), new dependency | No |
| Tool-call spans | Made when the tool results reach the next agent turn | No tau2 change (E2); args, result, error all there | Duration not real (tools take ms) - shortcut | **Yes** |
| | Patch tau2's environment at runtime | Real timing | Reaches into tau2 internals | No |
| Tracing on | `--trace` flag on eval | CI and plain runs need no server | One more flag | **Yes** |
| Taxonomy sample | 9 existing no-human conversations (12/15/17, k=3) **+ the next 6 train tasks in split order (0, 1, 3, 4, 5, 7), k=1** | 15 conversations; a fixed rule, not hand-picked; task 0 is a "write nothing" task | ~2-3 h unattended, Rs 0 | **Yes (Q1)** |
| | Only the existing 9 | Free (cache replay) | 4 failures: too few to call one type "most common" | No |
| | All 30 train tasks | Most evidence | ~12 h, delays #6 a day | No |
| Before / after | Same 15 conversations' tasks and k, setup no human; only the fix changes | Fair comparison; before = cached, free | After = ~15 fresh conversations (~5-6 h) | **Yes** |

**Order:** (1) build tracing + save tau2's full results; (2) replay the #4 runs with `--trace` (free) and check
carry-in (a): the re-run of review-all made 16 fresh calls in 15.2, so a replay is not always exact; find why
before trusting before/after; (3) run the 6 new tasks; (4) taxonomy to NOTES, **show you the taxonomy and the fix I
propose before building it**; (5) fix, after-run, numbers to NOTES and DECISIONS.

**Tests:** span tree on the fake-model graph (propose -> LLM span, review -> approval span) with OpenTelemetry's
in-memory exporter; a cached call still makes an LLM span with `cached=true`.

**Questions for you:**
- **Q1.** Widen the practice set with the next 6 train tasks at k=1 (~2-3 h, Rs 0)? Rec: yes; 4 failures cannot
  rank failure types.
- **Q2.** Add a metric "correct actions denied" (reviewer denied an action the ideal reviewer would approve)? The AI
  reviewer did exactly this in 17.1 and no metric shows it. The spec does not list it. Rec: yes, in this ticket
  (a pure function on the records + one test, ~15 lines), so #6 reports it.
