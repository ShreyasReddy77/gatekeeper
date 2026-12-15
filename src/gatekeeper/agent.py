"""The agent: a LangGraph graph that tau2 runs once per agent turn (G4). The model proposes a reply, the review gate
picks the actions a reviewer must see, and only approved actions go back to tau2, which runs them and keeps the
conversation, the airline tools and the scorer (E2). The review setup and the reviewer are inputs to the graph, so
later setups plug in without changing it. Importing this module registers the agent with tau2.
"""

from typing import Any, Literal, Protocol, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel
from tau2.agent.llm_agent import LLMAgent
from tau2.data_model.message import AssistantMessage, Message, MultiToolMessage, ToolCall
from tau2.environment.tool import Tool
from tau2.registry import registry

from gatekeeper.bridge import ask

AGENT_NAME = "gateway_agent"

ReviewSetup = Literal["no human"]  # TODO(#4): review every write action, review money actions, AI reviewer.
Decision = Literal["approve", "deny", "escalate"]


class Reviewer(Protocol):
    """The ideal reviewer, the AI reviewer or the human inbox (H5): an action in, a decision out."""

    def __call__(self, action: ToolCall) -> Decision: ...


class Review(BaseModel):
    """One approval: the action a reviewer was asked about and what it decided."""

    action: ToolCall
    decision: Decision


class Turn(TypedDict, total=False):
    """The graph's state for one agent turn. Each node returns only the keys it sets."""

    messages: list[Message]  # The conversation so far, system prompt first, as tau2 holds it.
    trial: int  # tau2's seed for this trial: part of every cache key, so each trial is a fresh answer (E4).
    proposed: AssistantMessage  # The model's reply before review.
    reply: AssistantMessage  # What goes back to tau2: the approved actions only.


def needs_review(setup: ReviewSetup, action: ToolCall) -> bool:
    """The one review gate (H4): does this action wait for a reviewer? Under "no human", never."""
    return False


def build_agent_graph(
    model: str, tools: list[Tool], setup: ReviewSetup, reviewer: Reviewer | None
) -> CompiledStateGraph[Turn, None, Turn, Turn]:
    """propose -> review -> end. No checkpointer yet: nothing pauses until a human reviews (#4, #7)."""

    def propose(turn: Turn) -> Turn:
        return {"proposed": ask(model, turn["messages"], tools, trial=turn["trial"])}

    def review(turn: Turn) -> Turn:
        proposed = turn["proposed"]
        actions = proposed.tool_calls or []
        reviews = []
        for action in actions:
            if not needs_review(setup, action):
                continue
            if reviewer is None:
                raise ValueError(f"review setup {setup!r} sent {action.name} for review but has no reviewer")
            reviews.append(Review(action=action, decision=reviewer(action)))
        stopped = {review.action.id for review in reviews if review.decision != "approve"}
        # shortcut: a stopped action is dropped without a tool result, so the agent never hears it was denied (H2);
        # #4 answers it with a "denied" tool result before any setup can deny.
        approved = [action for action in actions if action.id not in stopped]
        raw_data: dict[str, Any] = proposed.raw_data | {
            "proposed": [action.model_dump() for action in actions],
            "reviews": [review.model_dump() for review in reviews],
        }
        return {"reply": proposed.model_copy(update={"tool_calls": approved or None, "raw_data": raw_data})}

    graph = StateGraph(Turn)
    # LangGraph's types want a TypedDict to carry __required_keys__ as a ClassVar, which mypy's TypedDict lacks.
    graph.add_node("propose", propose)  # type: ignore[call-overload]
    graph.add_node("review", review)  # type: ignore[call-overload]
    graph.add_edge(START, "propose")
    graph.add_edge("propose", "review")
    graph.add_edge("review", END)
    return graph.compile()


class GatewayAgent(LLMAgent):
    """tau2's LLMAgent (system prompt, policy, tools, stop rules) whose turn is one run of the agent graph."""

    def __init__(self, tools: list[Tool], domain_policy: str, llm: str, llm_args: dict[str, Any]) -> None:
        super().__init__(tools=tools, domain_policy=domain_policy, llm=llm, llm_args=llm_args)
        self.graph = build_agent_graph(llm, tools, llm_args["review_setup"], reviewer=None)

    def _generate_next_message(self, message: Any, state: Any) -> AssistantMessage:
        if isinstance(message, MultiToolMessage):
            state.messages.extend(message.tool_messages)
        else:
            state.messages.append(message)
        # tau2 calls set_seed(seed) on the agent before each trial, which stores it in llm_args.
        turn = self.graph.invoke({"messages": state.system_messages + state.messages, "trial": self.llm_args["seed"]})
        reply: AssistantMessage = turn["reply"]
        return reply


def create_gateway_agent(tools: list[Tool], domain_policy: str, **kwargs: Any) -> GatewayAgent:
    """tau2 builds the agent through this factory for every conversation; llm_args carries the review setup."""
    return GatewayAgent(tools=tools, domain_policy=domain_policy, llm=kwargs["llm"], llm_args=kwargs["llm_args"])


registry.register_agent_factory(create_gateway_agent, AGENT_NAME)
