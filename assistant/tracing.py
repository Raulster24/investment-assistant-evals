"""Arize Phoenix tracing setup (OpenTelemetry + OpenInference).

Every assistant call is traced as a span tree: a parent "assistant.answer" span
with the retrieval step and the Claude call nested inside it. Traces are sent to
the local Phoenix collector and viewable in the Phoenix UI. If Phoenix is not
running, the exporter simply fails quietly and the assistant keeps working.
"""
from openinference.instrumentation.anthropic import AnthropicInstrumentor
from opentelemetry import trace
from phoenix.otel import register

from .config import config

_tracer = trace.get_tracer("investment-assistant")
_initialized = False


def setup_tracing(project_name: str = "investment-assistant"):
    """Register the Phoenix exporter and auto-instrument the Anthropic SDK. Idempotent."""
    global _tracer, _initialized
    if _initialized:
        return _tracer
    tracer_provider = register(
        project_name=project_name,
        endpoint=f"{config.phoenix_endpoint}/v1/traces",
        set_global_tracer_provider=True,
    )
    AnthropicInstrumentor().instrument(tracer_provider=tracer_provider)
    _tracer = tracer_provider.get_tracer("investment-assistant")
    _initialized = True
    return _tracer


def get_tracer():
    return _tracer
