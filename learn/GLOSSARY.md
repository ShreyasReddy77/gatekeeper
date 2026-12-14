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
| **Money action** | A write action that moves money. | Cancelling with a refund, sending a compensation certificate. |
| **Review setup** | Where the human sits: which actions wait for approval. | "Review only money actions." |
| **Reviewer** | Whoever approves or rejects an action before it runs. | A support lead clicking Approve on a refund. |
| **Ideal reviewer** | In the eval, a stand-in human who knows the correct actions and approves only those. | Rejects a refund the policy does not allow. |
| **AI reviewer** | A second model that reads the policy, approves clear cases and calls a human when unsure. | Approves a baggage change, asks a human about an unusual refund. |
| **Approval** | One request for a human decision on one action. | "Cancel reservation 4WQ150, refund $320? Approve / Reject." |
| **Human load** | Approvals asked per conversation: the cost of the human. | 1.4 approvals per conversation. |
| **Escalation** | The agent or AI reviewer handing the case to a human. | "Transferring you to a human agent." |
| **Mistake stopped** | A wrong action the reviewer rejected before it ran. | Refund on a non-refundable ticket, rejected. |
| **Mistake let through** | A wrong action that ran because nobody reviewed it or the reviewer approved it. | A cabin change on basic economy that went through. |
| **pass^1** | Share of tasks solved on a single try. | 30 of 50 trials correct: 60%. |
| **pass^k** | Share of tasks solved in all k of k tries: reliability, not luck. pass^4 is the headline. | Mia's cancellation correct in 4 of 4 trials counts; 3 of 4 does not. |
| **Pilot gate** | A small real run before building, to measure cost and reliability and decide go or cut. | 3 tasks per model showed 11.3 agent calls per conversation: 4.1 days of quota, not 2. |
| **Tool-call reliability** | Share of agent turns whose tool calls were valid JSON and ran without error. | Gemini 95%: 19 of 20 turns. |
| **Thought signature** | An opaque token Gemini 3 attaches to each tool call; the next request must send it back or Gemini answers 400. | `extra_content.google.thought_signature` kept in `llm.ToolCall`. |
| **Practice tasks** | Tasks used to build and tune the agent (tau2's "train" split, 30 tasks). | Tasks we look at while fixing a failure. |
| **Test tasks** | Tasks kept aside for the final measured run (tau2's "test" split, 20 tasks). | Never looked at while tuning. |
