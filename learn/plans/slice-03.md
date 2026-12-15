# Slice 03 - Review setups: review gate, ideal reviewer, AI reviewer (#4)

**What:** the three remaining setups plug into the agent graph from #3: **review every write**, **review money
actions** and **AI reviewer**. One gate (`needs_review`) picks the actions a reviewer must see; a reviewer answers
approve / deny / escalate; a denied action never runs and the agent is told so and carries on (H2). The eval runs
any of the 4 setups and also prints human load, mistakes stopped, mistakes let through and escalation rate.
**Why:** this is the experiment itself. #6 runs these setups on the 20 test tasks; #9 shows the comparison.

```mermaid
flowchart LR
    P["propose<br/>(kimi)"] --> R{"review<br/>needs_review(setup, action)?"}
    R -->|"read, or not gated"| OUT["reply to tau2<br/>(tau2 runs it)"]
    R -->|"gated write"| V["reviewer<br/>ideal | AI (Gemini)"]
    V -->|approve| OUT
    V -->|"escalate (AI only)"| H["human path = ideal reviewer<br/>(stands in for a person in the eval)"]
    H --> OUT
    V -->|deny| D["tool result: 'denied, not run'"]
    H -->|deny| D
    D -->|"agent tries again, same turn (max 3)"| P
```

**Facts found (tau2 code):** tau2 marks 6 airline tools WRITE: book_reservation, cancel_reservation,
update_reservation_flights, update_reservation_baggages, update_reservation_passengers, send_certificate. The gate
reads that marking from tau2 (no copied list). tau2 hands the agent factory the `task`, so the ideal reviewer can be
built per conversation from its gold actions, matched with tau2's own `Action.compare_with_tool_call`. The 7 tasks
without gold actions (train 0, 10, 28, 34, 46; test 26, 31) all have an empty action list and a DB check: the right
outcome is "write nothing".

| Choice | Option | Good | Bad | Chosen? |
|---|---|---|---|---|
| Pause for review | Plain call: the review node calls the reviewer and waits for its answer | Small; every eval reviewer (ideal, AI) answers at once | No real pause: nothing can wait hours for a person | **Yes (asks you, Q1)** |
| | LangGraph `interrupt` + checkpointer (ticket text) | The mechanism a live inbox needs | The live inbox was dropped (G16); adds a checkpointer and resume code nothing uses | No |
| Money tools | All WRITE tools except `update_reservation_passengers` (5 tools: book, cancel, flights, baggage, certificate) | Each moves money: payment, refund or compensation | Changing flights can cost 0; still gated | **Yes** |
| 7 tasks without gold | Ideal reviewer denies every write there | Matches tau2's scoring: any write fails the DB check | None found | **Yes** |
| Denied action | Agent's history gets the proposal + a "denied, not run" tool result; graph proposes again in the same turn, up to 3 denials, then the conversation ends with an error (a failure) | Agent "carries on" (H2); tau2 untouched (E2) | Extra agent calls; cap is a judgement | **Yes** |
| Mixed message (one approved + one denied call) | Hold back the whole message; approved call gets "not run, another action was denied" | Never half-runs a plan | Rare (airline policy: one tool call at a time); marked as shortcut | **Yes** |
| Reviewer input | Action + conversation so far (ideal ignores the conversation) | AI reviewer needs it to judge "did the user confirm?" | Interface is no longer "action only" | **Yes** |
| AI reviewer model | Gemini 3.5 Flash-Lite (another vendor than kimi) | Fast, 500 req/day is ~5x one setup's writes, wired already | Weak as an agent (0/3); unclear as a judge | **Yes (asks you, Q2)** |
| | glm-5.3-flash on NIM | No daily cap, maybe stronger | Same busy NIM queue as kimi, adds wall time, not piloted | No |
| What is a "mistake" | A proposed write the ideal reviewer would deny; flagged per action in the trial record (E5) | One definition for all 4 setups | Needs the gold actions at record time (tau2 gives them) | **Yes** |

**Metrics added (pure functions of the records):** human load = reviews a human (or its ideal stand-in) decided per
conversation; mistakes stopped / let through = mistake actions denied / run; escalation rate = AI escalations / AI
reviews. Reviewer model calls go through the gateway and count in the record's calls, tokens and cost.

**Acceptance run:** the 3 new setups x tasks 12, 15, 17 x k=3 = 27 kimi conversations. Up to the first denial
they replay the no-human cache for free, so new calls only where a reviewer changed something. The no-human records
are rebuilt from the cache (0 calls) to gain the mistake flags. Tests: gate (review-all vs money-only, reads never),
denial keeps the airline data unchanged and the agent continues, ideal reviewer, AI escalation reaching the human
path, new metrics on hand-built records.

**Questions for you:**
- **Q1.** Drop the interrupt + checkpointer from this ticket (the live inbox it served is gone, G16)? Rec: yes.
- **Q2.** AI reviewer = Gemini 3.5 Flash-Lite? Rec: yes; a weak reviewer is a real result, and escalation covers it.
- Note: G14 dropped "review every write" from the final run, G16 says all 4 setups stay. It costs one line to build,
  so it is built here; whether #6 measures it is decided by wall time at #6.

**Changed after approval (G17):** money tools = `cancel_reservation`, `send_certificate` only; after 3 denials the
turn ends with a fixed "I can't complete that action" reply, not an error.
