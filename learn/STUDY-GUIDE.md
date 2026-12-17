# Study guide: Gatekeeper

One page to revise before interviews. Numbers: final run records (`data/runs/final-*.jsonl`), NOTES.md, G14.

## 30-second pitch

"An AI support agent can cancel bookings and send refunds, so a company has to decide which actions a human
approves first. I built an airline support agent on tau2-bench, a public benchmark, and ran it under four review
setups: no human, review every write, review only money actions, and an AI reviewer. Reviewing only money actions,
the obvious answer, stopped zero of the agent's 14 wrong actions, because none of them involved money. A simulated
human approving every write action let none through: it stopped all 21 wrong proposals for about one click per
conversation. It ran 240 conversations
over 33 hours on free tiers, cost nothing, and every conversation can be replayed on the site."

## The problem

No human: mistakes reach customers. Approve everything: someone clicks all day. Nobody had numbers for the middle.

## Architecture

```mermaid
flowchart LR
    T["tau2 runner<br/>simulator + scorer"] --> A["agent graph<br/>propose -> policy check -> review gate"]
    A --> R["reviewer: none / ideal / AI"]
    A --> L["llm.py<br/>cache, pacing, retries, $0"]
    A --> F["records .jsonl"] --> M["metrics"] --> S[("Supabase")] -->|build time| W["Next.js on Vercel"]
```

## Five decisions

1. **Pilot first (G3, G14):** measured 3 tasks per model; NO GO on 2 days of quota, so kimi on NIM + a resumable run,
   k=3, full test split kept.
2. **Agent inside tau2's slot (G15):** tau2 keeps tools and scoring, so the numbers stay comparable.
3. **Mistake = what the scorer punishes (G17):** ideal reviewer approves only gold actions, by tau2's own comparison.
4. **Fix in code, not prompt (G19):** a bag-allowance check before the write; 10 -> 11 of 15 practice conversations.
5. **Rule changed in the open (G24):** a rule that ignores harm picked "no human"; added "lets no mistake through"
   and the site shows what the old rule picked.

## The real numbers (20 test tasks x 3 tries per setup)

| Setup | pass^3 (95%) | pass^1 | approvals / conv | stopped / let through | correct denied |
|---|---|---|---|---|---|
| No human | 0.45 (0.25-0.65) | 0.667 | 0 | 0 / 14 | 0 |
| Money only | 0.45 (0.25-0.65) | 0.667 | 0.08 | 0 / 14 | 0 |
| Every write | 0.55 (0.35-0.75) | 0.717 | 1.10 | 21 / 0 | 0 |
| AI reviewer | 0.45 (0.25-0.65) | 0.650 | 0 | 1 / 14 | 3 |

Pilot: kimi 2 of 3 solved, 100% valid tool calls, 48.8 s per call; Gemini Flash-Lite 0 of 3; Groq 49 days of quota.
Final run: about 33 h, $0, about 113K tokens per conversation (no human).

## Three things that did not work

1. The first recommendation rule picked "no human" while 14 wrong actions went through.
2. Reviewing only money actions stopped nothing: the mistakes were flight, bag and passenger changes.
3. The AI reviewer stopped 1 mistake and denied 3 correct actions; on reliability it could not be told apart from no human.

## Ten questions most likely asked

1. What did you find, in one sentence?
2. Why did money-only review stop nothing?
3. The intervals overlap: what can you actually claim?
4. What is pass^k and why pass^3?
5. Why bootstrap over tasks?
6. How does an ideal reviewer differ from a real one?
7. What happens when an action is denied?
8. Why fix the bag error with code, not a prompt?
9. Isn't changing the rule after the results cheating?
10. What would you change before a real deployment?
