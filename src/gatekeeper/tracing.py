"""Traces in a local Arize Phoenix (G5). Each conversation is one Phoenix session; its traces are the agent turns
and customer turns. Inside an agent turn: LangGraph's graph and node spans (from OpenInference's LangChain
instrumentor), the tool calls whose results just arrived, the model calls and the approvals. Until start() runs,
OpenTelemetry hands out spans that record nothing, so tests and untraced runs pay nothing.
"""

import json
from collections.abc import Iterator
from contextlib import contextmanager

from openinference.instrumentation.langchain import LangChainInstrumentor
from openinference.semconv.trace import OpenInferenceSpanKindValues, SpanAttributes
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from phoenix.otel import register
from tau2.data_model.message import ToolCall

tracer = trace.get_tracer("gatekeeper")
# The conversation running now, as "task 12 seed 300". The agent sets it when tau2 hands it the trial's seed; the
# customer simulator never sees the task, so it reads it here. shortcut: one conversation at a time
# (max_concurrency=1); give each turn its own session if conversations ever run in parallel.
session = ""


def start(project: str) -> TracerProvider:
    """Sends every span to Phoenix (http://localhost:6006) under the project. Spans leave in batches in the
    background, so the caller must shut the provider down at the end or the last batch is lost."""
    provider = register(project_name=project, batch=True)
    LangChainInstrumentor().instrument(tracer_provider=provider)
    return provider


@contextmanager
def turn(name: str, kind: OpenInferenceSpanKindValues) -> Iterator[trace.Span]:
    """The root span of one turn. Phoenix groups root spans into sessions by their session id."""
    attributes = {SpanAttributes.OPENINFERENCE_SPAN_KIND: kind.value, SpanAttributes.SESSION_ID: session}
    with tracer.start_as_current_span(name, attributes=attributes) as span:
        yield span


@contextmanager
def guardrail(name: str, action: ToolCall) -> Iterator[trace.Span]:
    """A check on one proposed action (an approval, the policy check): the action in; the caller sets the outcome."""
    attributes = {
        SpanAttributes.OPENINFERENCE_SPAN_KIND: OpenInferenceSpanKindValues.GUARDRAIL.value,
        SpanAttributes.INPUT_VALUE: f"{action.name} {json.dumps(action.arguments)}",
    }
    with tracer.start_as_current_span(name, attributes=attributes) as span:
        yield span
