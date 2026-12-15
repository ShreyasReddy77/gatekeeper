"""Plugs the gateway into tau2: `ask` sends tau2's messages through Gateway.complete for the agent (see agent.py)
and the customer simulator. tau2 still runs the conversation, the airline tools and the scorer (E2); only the one
method that asks a model for the next message is replaced. Importing this module registers the simulator with tau2.
"""

import json
from typing import Any

from openinference.semconv.trace import OpenInferenceSpanKindValues
from tau2.data_model.message import AssistantMessage, Message, MultiToolMessage, ToolMessage, UserMessage
from tau2.data_model.message import ToolCall as Tau2ToolCall
from tau2.environment.tool import Tool
from tau2.registry import registry
from tau2.user.user_simulator import UserSimulator
from tau2.utils.errors import NonRetryableError
from tau2.utils.llm_utils import to_litellm_messages

from gatekeeper import tracing
from gatekeeper.llm import Completion, DailyQuotaUsed, Messages, RateLimited, ToolCall, Tools, complete, paused

USER_NAME = "gateway_user"
# The argument a tool call gets when the model's JSON could not be read. No airline tool takes it, so tau2's
# environment answers "Error: ..." and the agent sees its mistake; the pilot counts these as malformed.
UNPARSED = "unparsed_arguments"
# tau2's ToolCall has no room for provider data, so each call's extra_content waits here, by call id, until the
# call is sent back in the next request. Cached replies refill it, so a re-run replays the same requests.
EXTRA_CONTENT: dict[str, dict[str, Any]] = {}


class RunPaused(NonRetryableError):
    """A quota stop inside a conversation. tau2 retries a conversation on any other error and then moves on to the
    next task; NonRetryableError is the one error that stops the whole run."""


def ask(model: str, messages: list[Message], tools: list[Tool] | None, trial: int) -> AssistantMessage:
    """What tau2's own `generate` does, but through the gateway: tau2 messages in, a tau2 AssistantMessage out.
    trial is tau2's seed for this trial, so each trial gets its own cached answers (E4)."""
    completion = complete_or_pause(
        model, provider_messages(messages), trial, [tool.openai_schema for tool in tools] if tools else None
    )
    EXTRA_CONTENT.update({call.id: call.extra_content for call in completion.tool_calls if call.extra_content})
    return AssistantMessage(
        role="assistant",
        content=completion.text or None,
        tool_calls=[tau2_tool_call(call) for call in completion.tool_calls] or None,
        cost=0.0,  # Free tiers (G2); tau2 drops the run's cost total if any message has none.
        usage={"prompt_tokens": completion.input_tokens, "completion_tokens": completion.output_tokens},
        # The trial record keeps what the pilot reports per task (cache hits, the 429/503 retries) and the call's time.
        raw_data={"cached": completion.cached, "retries": completion.retries, "latency_ms": completion.latency_ms},
    )


def complete_or_pause(model: str, messages: Messages, trial: int, tools: Tools | None = None) -> Completion:
    """Gateway.complete, with a quota stop raised as the one error that stops tau2's whole run."""
    try:
        return complete(model, messages, trial=trial, tools=tools)
    except (DailyQuotaUsed, RateLimited) as error:
        raise RunPaused(paused(error)) from error


def provider_messages(messages: list[Message]) -> list[dict[str, Any]]:
    """tau2's messages in the strict OpenAI shape: NIM rejects `"tool_calls": null`, and a tool call carries its
    name only inside "function" (tau2 also puts it at the top level, which strict providers may refuse), plus the
    extra_content its provider sent with it."""
    cleaned = []
    for message in to_litellm_messages(messages):
        message = {key: value for key, value in message.items() if value is not None}
        if "tool_calls" in message:
            message["tool_calls"] = [
                {k: v for k, v in call.items() if k != "name"}
                | ({"extra_content": EXTRA_CONTENT[call["id"]]} if call["id"] in EXTRA_CONTENT else {})
                for call in message["tool_calls"]
            ]
        cleaned.append(message)
    return cleaned


def tau2_tool_call(call: ToolCall) -> Tau2ToolCall:
    """The model's tool call as tau2 wants it, with the arguments parsed. Unreadable arguments go to tau2 as
    {UNPARSED: text}, so the failure shows up in the conversation instead of crashing it."""
    try:
        arguments = json.loads(call.arguments)
    except json.JSONDecodeError:
        arguments = None
    if not isinstance(arguments, dict):
        arguments = {UNPARSED: call.arguments}
    return Tau2ToolCall(id=call.id, name=call.name, arguments=arguments)


class GatewayUser(UserSimulator):
    """tau2's customer simulator (its instructions and stop rules) with its model call sent through the gateway."""

    def _generate_next_message(self, message: Any, state: Any) -> UserMessage:
        if isinstance(message, MultiToolMessage):
            state.messages.extend(message.tool_messages)
        elif isinstance(message, ToolMessage) or message.has_content() or message.is_tool_call():
            state.messages.append(message)
        # The simulator is a model playing the customer, so tau2 swaps the roles before asking it.
        with tracing.turn("customer turn", OpenInferenceSpanKindValues.CHAIN):
            reply = ask(self.llm, state.system_messages + state.flip_roles(), self.tools, trial=self.llm_args["seed"])
        tool_calls = reply.tool_calls and [call.model_copy(update={"requestor": "user"}) for call in reply.tool_calls]
        return UserMessage(
            role="user",
            content=reply.content,
            tool_calls=tool_calls,
            cost=reply.cost,
            usage=reply.usage,
            raw_data=reply.raw_data,
        )


registry.register_user(GatewayUser, USER_NAME)
