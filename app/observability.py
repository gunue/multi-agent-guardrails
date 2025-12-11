"""Observability setup for Langfuse and OpenInference instrumentation."""

from langfuse import Langfuse
from openinference.instrumentation.openai_agents import OpenAIAgentsInstrumentor
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

from app.config import Settings


def init_langfuse(settings: Settings) -> Langfuse:
    """
    Initialize Langfuse client with credentials from settings.

    Args:
        settings: Application settings containing Langfuse configuration

    Returns:
        Configured Langfuse client
    """
    return Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        host=settings.langfuse_url
    )


def init_openinference(settings: Settings) -> None:
    """
    Initialize OpenInference instrumentation with Langfuse as the backend.

    This sets up OpenAI Agents SDK instrumentation to automatically send
    spans to Langfuse via OTLP. The OTLP endpoint and headers are configured
    via environment variables (OTEL_EXPORTER_OTLP_ENDPOINT and
    OTEL_EXPORTER_OTLP_HEADERS) which should be set before calling this.

    Args:
        settings: Application settings containing Langfuse configuration
    """
    # Simply instrument - environment variables will be picked up automatically
    # This matches the Langfuse documentation approach
    OpenAIAgentsInstrumentor().instrument()
