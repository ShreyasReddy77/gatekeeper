# Glossary

Plain-English domain terms, each with an airline example. No implementation details. Names and numbers in the
examples are made up to illustrate; real numbers come only from runs.

| Term | Meaning | Airline example |
|---|---|---|
| **Task** | One customer situation from tau2-bench, with a goal and the correct outcome. | "Mia wants to cancel her Las Vegas trip and get a refund." |
| **Run** | One go through a set of tasks with one model and one review setup. | All 20 test tasks with Groq gpt-oss-120b under "review money actions". |
| **Trial** | One attempt at one task; a task is tried k times to see if the agent is reliable. | Trial 3 of 4 of Mia's cancellation. |
| **Conversation** | The back-and-forth between the customer and the agent in one trial. | Mia asks, the agent looks up her reservation, explains the rule, cancels. |
| **Customer simulator** | A model playing the customer from the task's script. | It plays Mia, who insists she has insurance. |
| **Policy** | The airline's written rules the agent must follow. | "Basic economy cannot be changed." |
| **Write action** | An action that changes the airline's records. | Booking, cancelling, changing a flight or baggage. |
| **Money action** | A write action that moves money; here exactly `cancel_reservation` and `send_certificate` (G17). | Cancelling with a refund, sending a compensation certificate. |
| **Review setup** | Where the human sits: which actions wait for approval. | "Review only money actions." |
| **Reviewer** | Whoever approves or rejects an action before it runs. | A support lead clicking Approve on a refund. |
| **Ideal reviewer** | In the eval, a stand-in human who knows the correct actions and approves only those: an action is approved if tau2's own comparison matches it to one of the task's gold actions. | Rejects a refund the policy does not allow. |
| **AI reviewer** | A second model that reads the policy, approves clear cases and calls a human when unsure. | Approves a baggage change, asks a human about an unusual refund. |
| **Approval** | One request for a human decision on one action. | "Cancel reservation 4WQ150, refund $320? Approve / Reject." |
| **Human load** | Human decisions per conversation: the cost of the human. Under "AI reviewer" only the escalated ones count. | 1.4 human decisions per conversation. |
| **Escalation** | The agent or AI reviewer handing the case to a human. | "Transferring you to a human agent." |
| **Mistake stopped** | A wrong action the reviewer rejected before it ran. | Refund on a non-refundable ticket, rejected. |
| **Mistake let through** | A wrong action that ran because nobody reviewed it or the reviewer approved it. | A cabin change on basic economy that went through. |
| **Mistake** | A proposed write action the ideal reviewer would deny, flagged in every setup. Counted once per wrong action (name + arguments) per conversation, however often it is retried. | The agent tries to cancel a basic-economy booking 3 times: one mistake. |
| **Escalation rate** | Share of the AI reviewer's decisions it passed to a human because it was unsure. | 2 escalations in 10 AI reviews: 20%. |
| **Review gate** | The one rule (`needs_review`) that decides from the setup and the tool name whether an action waits for a reviewer. Read tools never wait. | Under "review only money actions", `cancel_reservation` waits and `update_reservation_baggages` runs. |
| **Gold actions** | The task's list of correct actions (reads and writes); tau2 scores the final airline data against the writes. | Task 15's gold: one `update_reservation_flights` on M05KNL, paid by gift card. |
| **Denial loop** | A denied action never runs: the agent gets a "denied" tool result and proposes again in the same turn, at most 3 times, then says it cannot complete the action. | Denied cancel, agent explains the policy instead. |
| **pass^1** | Share of tasks solved on a single try. | 30 of 50 trials correct: 60%. |
| **pass^k** | Share of tasks solved in all k of k tries: reliability, not luck. pass^3 is the headline (G14). | Mia's cancellation correct in 3 of 3 trials counts; 2 of 3 does not. |
| **Pilot gate** | A small real run before building, to measure cost and reliability and decide go or cut. | 3 tasks per model showed 11.3 agent calls per conversation: 4.1 days of quota, not 2. |
| **Tool-call reliability** | Share of agent turns whose tool calls ran without an error. A tool's own refusal counts as an error too, so it is a lower bound on valid calls. | Gemini 95%: 19 of 20 turns. |
| **Thought signature** | An opaque token Gemini 3 attaches to each tool call; the next request must send it back or Gemini answers 400. | `extra_content.google.thought_signature` kept in `llm.ToolCall`. |
| **Agent candidate** | A model tried as the support agent in the pilot. | Gemini 3.5 Flash-Lite and Groq gpt-oss-120b. |
| **Malformed tool call** | A tool call whose arguments are not readable JSON; the bridge hands tau2 `{"unparsed_arguments": text}` so the agent sees the error. | `{"user_id": ` cut off mid-reply. |
| **The cut** | What the plan drops, in a fixed order, when the projected run does not fit the quota: k from 4 to 3, then the "review every write action" setup. | k=3, 3 setups: 4.08 days of Gemini quota. |
| **Practice tasks** | Tasks used to build and tune the agent (tau2's "train" split, 30 tasks). | Tasks we look at while fixing a failure. |
| **Test tasks** | Tasks kept aside for the final measured run (tau2's "test" split, 20 tasks). | Never looked at while tuning. |
| **Trial record** | One line of JSON per conversation with everything a metric needs: actions proposed, reviews, actions run, reward, tokens, cost, time. | `data/runs/no-human-practice.jsonl`, 9 lines for 3 tasks x 3 trials. |
| **Tool accuracy** | Share of the agent's actions that ran without a tool error (a tool's own refusal counts as an error). | A `get_reservation_details` that answers "reservation not found" counts against it. |
| **Seed** | The number tau2 gives each trial so its randomness repeats; the gateway puts it in the cache key so each trial has its own cached replies. | Trial 2 of task 12 always gets the same seed, so a re-run replays it free. |
| **State / node / edge (LangGraph)** | State: the typed dict passed through the graph. Node: a function that reads state and returns the keys it changes. Edge: which node runs next. | `propose` writes the model's proposed actions; the edge sends them to `review`. |
| **Span** | One timed step with its inputs and outputs: a model call, an approval, a tool call, a graph node. Spans nest. | The `approval` span sits inside the `review` node span and holds "approve". |
| **Trace** | A tree of spans under one root span. Here each agent turn and each customer turn is one trace. | One agent turn: `agent turn` -> `LangGraph` -> `propose` -> model call. |
| **Session (Phoenix)** | All traces of one conversation, grouped by the session id on their root spans. | `task 12 seed 361454` is trial 2 of task 12. |
| **OpenTelemetry / OpenInference** | OpenTelemetry: the standard way to make and send spans. OpenInference: its conventions for AI spans (span kinds LLM, TOOL, GUARDRAIL, token counts), which Phoenix reads. | `openinference.span.kind = "GUARDRAIL"` makes Phoenix show a span as an approval. |
| **Correct action denied** | An action the ideal reviewer would approve that a reviewer denied, counted once per action per conversation. The cost of a reviewer that says no too often. | The AI reviewer denied a correct flight change in 17.1 of the #4 run. |
| **Failure taxonomy** | The failed conversations sorted into failure types, with a count and an example trace for each; the most common type gets the fix. | NOTES.md, ticket #5. |
| **Policy check (guardrail)** | Code that checks a proposed action against a rule before it runs, without a model or a human. Blocked actions go back to the agent with the reason. | `baggage_error` in agent.py blocked 3 bags with 1 paid on a Gold economy booking in 17.2. |
| **95% confidence interval (bootstrap over tasks)** | A range that would hold the true pass^k about 95 times in 100. Made by drawing the 20 tasks again with replacement 10,000 times, computing pass^k each time and keeping the middle 95%. | pass^1 0.83, interval 0.50 to 1.00 on 6 practice conversations: too few to trust a small difference. |
| **RLS (row level security)** | Postgres rules that say which rows a role may read or change. With RLS on, a role with no matching policy gets nothing. | `setup_results`: one select policy for `anon`, so the website's public key reads and cannot write. |
| **Upsert** | Insert a row, or replace it if its key already exists, so writing twice leaves one row. | `ON CONFLICT (setup) DO UPDATE` in `final.publish`. |
| **Static export / build time** | The site's pages are made once into plain HTML files when it is built, not on each visit. Data is read at that moment only. | `npm run build` reads the 4 Supabase rows; a paused database later does not empty the site. |
| **CDN (content delivery network)** | Servers in many places that keep copies of files and hand them to the nearest visitor. No code runs; it only serves files. | Vercel's CDN serves `web/out`'s HTML to a founder's browser; Supabase is never called on a visit. |
| **Preview deployment** | A copy of the site that Vercel builds for every pushed branch or pull request, at its own long address, so a change can be seen before it reaches `main`. | A push to `slice-07-deploy` gets its own `gatekeeper-...vercel.app` address; the short address stays on `main`. |
| **generateStaticParams** | A Next.js function that lists every value of a URL's variable part, so the build makes one page for each. | One `/replay/[id]` page per exported conversation, e.g. `/replay/no-human-12-0`. |
| **Server vs client component** | A server component runs only at build time and sends HTML; a client component (`"use client"`) also runs in the browser, for clicks and keys. | `report/page.tsx` is server; `PrintButton.tsx` is client because it calls `window.print()`. |
| **Pareto line** | The line through the setups no other setup beats on both measures at once (more reliable and fewer clicks). | The dashed line on the Home chart. |
| **Design tokens** | Named colours and fonts (`--ink`, `--vivid`, `--human`) set once and used everywhere, so a theme or print swaps them in one place. | `@media print` swaps in light tokens, so the report prints dark on light (G23). |
| **Print stylesheet** | CSS that applies only when printing (`@media print`, Tailwind `print:`): hides controls, shrinks type, sets page margins. | The nav and "Download PDF" button are hidden in print; the report fits one A4 or Letter page. |
| **prefers-reduced-motion** | A user's system setting asking for less motion; the site then swaps moves for instant changes. | The chart reveal and the trace player's slides become instant. |
| **Human moment** | A point in a conversation where a human decided: approved or denied an action, or answered an AI reviewer's escalation. The replay marks each with a coral node, tick and "Human review" label (G23). | <kbd>H</kbd> in `/replay/review-every-write-action-6-0` jumps to the human's approval. |
| **Hairline frame** | A 1px border drawn around each page section, with small coloured squares where the lines cross; the site's main visual device (G23). | `components/Frame.tsx` wraps the Home hero and chart; the squares are coral and violet. |
| **Recommended setup** | The setup the site recommends, the fewest human clicks among setups that let no mistake through and are not below review-all's 95% lower bound (G24; the rule fixed before the results, without the first condition, picked "no human"). | `recommend()` in `web/lib/recommend.ts`. |
| **Discovery doc** | The first document of an engagement: the customer's problem, who it is for, what "good" means and the limits found, written before building. | `docs/DISCOVERY.md`: the "where should the human sit" question, the metrics, the pilot's NO GO. |
| **Runbook** | Step-by-step instructions to operate a system and recover when it stops, so someone else can run it without the author. | `docs/RUNBOOK.md`: "exit code 3" means a daily quota; the run restarts itself an hour later. |
| **Ship gate** | The last slice of a project: the documents a stranger needs to understand, trust and run it (README, decisions, what didn't work, interview prep). | Ticket #11: README, DISCOVERY, RUNBOOK, INTERVIEW, STUDY-GUIDE, video shot list. |
