"""Lightweight OpenTelemetry tracing (optional — graceful if not installed)."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Optional

from nayan.observability.logging import get_logger

log = get_logger(__name__)

_tracer = None


def setup_tracing(service_name: str = "nayan") -> None:
    """Initialise OpenTelemetry SDK with a console exporter."""
    global _tracer
    try:
        from opentelemetry import trace
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import (
            BatchSpanProcessor,
            ConsoleSpanExporter,
        )

        resource = Resource.create({"service.name": service_name})
        provider = TracerProvider(resource=resource)
        processor = BatchSpanProcessor(ConsoleSpanExporter())
        provider.add_span_processor(processor)
        trace.set_tracer_provider(provider)
        _tracer = trace.get_tracer(service_name)
        log.info("tracing_initialised", service=service_name)
    except ImportError:
        log.debug("opentelemetry not installed — tracing disabled")
    except Exception as exc:
        log.warning("tracing_init_failed", error=str(exc))


@contextmanager
def trace_span(name: str, attributes: Optional[dict] = None):
    """Context manager for a traced span (no-op when tracing is unavailable)."""
    if _tracer is None:
        yield None
        return
    with _tracer.start_as_current_span(name, attributes=attributes or {}) as span:
        yield span
