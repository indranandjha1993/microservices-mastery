"""OpenTelemetry distributed tracing setup."""

import os
from typing import Optional

try:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.exporter.jaeger.thrift import JaegerExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    from opentelemetry.instrumentation.psycopg2 import Psycopg2Instrumentor
    from opentelemetry.sdk.resources import SERVICE_NAME, Resource
except ImportError:
    raise ImportError(
        "OpenTelemetry packages not installed. "
        "Install with: pip install opentelemetry-api opentelemetry-sdk "
        "opentelemetry-exporter-jaeger opentelemetry-instrumentation-fastapi"
    )


class TracingConfig:
    """Configuration for distributed tracing."""

    def __init__(
        self,
        service_name: str,
        jaeger_host: str = "localhost",
        jaeger_port: int = 6831,
        sample_rate: float = 1.0,
        environment: str = "development",
    ):
        """
        Initialize tracing configuration.

        Args:
            service_name: Name of the service
            jaeger_host: Jaeger collector host
            jaeger_port: Jaeger collector port
            sample_rate: Trace sampling rate (0-1)
            environment: Environment name
        """
        self.service_name = service_name
        self.jaeger_host = jaeger_host
        self.jaeger_port = jaeger_port
        self.sample_rate = sample_rate
        self.environment = environment


class TracingProvider:
    """Manages OpenTelemetry tracing setup."""

    def __init__(self, config: TracingConfig):
        """
        Initialize tracing provider.

        Args:
            config: Tracing configuration
        """
        self.config = config
        self.tracer_provider: Optional[TracerProvider] = None
        self.tracer: Optional[trace.Tracer] = None

    def setup(self) -> trace.Tracer:
        """
        Setup OpenTelemetry tracing.

        Returns:
            Tracer instance
        """
        # Create resource
        resource = Resource.create({
            SERVICE_NAME: self.config.service_name,
            "environment": self.config.environment,
        })

        # Create tracer provider
        self.tracer_provider = TracerProvider(resource=resource)

        # Setup Jaeger exporter
        jaeger_exporter = JaegerExporter(
            agent_host_name=self.config.jaeger_host,
            agent_port=self.config.jaeger_port,
        )

        # Add batch span processor
        self.tracer_provider.add_span_processor(
            BatchSpanProcessor(jaeger_exporter)
        )

        # Set global tracer provider
        trace.set_tracer_provider(self.tracer_provider)

        # Get tracer
        self.tracer = trace.get_tracer(__name__)

        return self.tracer

    def instrument_fastapi(self, app) -> None:
        """
        Instrument FastAPI application.

        Args:
            app: FastAPI application
        """
        if not self.tracer_provider:
            raise RuntimeError("Tracing not setup. Call setup() first.")

        FastAPIInstrumentor.instrument_app(app)

    def instrument_httpx(self) -> None:
        """Instrument httpx client."""
        HTTPXClientInstrumentor().instrument()

    def instrument_sqlalchemy(self, engine) -> None:
        """
        Instrument SQLAlchemy.

        Args:
            engine: SQLAlchemy engine
        """
        SQLAlchemyInstrumentor().instrument(
            engine=engine,
        )

    def instrument_psycopg2(self) -> None:
        """Instrument psycopg2 (PostgreSQL)."""
        Psycopg2Instrumentor().instrument()

    def shutdown(self) -> None:
        """Shutdown tracer provider."""
        if self.tracer_provider:
            self.tracer_provider.force_flush()


class SpanHelper:
    """Helper methods for working with spans."""

    @staticmethod
    def create_span(name: str, attributes: dict = None) -> "Span":
        """
        Create a span in the current context.

        Args:
            name: Span name
            attributes: Span attributes

        Returns:
            Span instance
        """
        tracer = trace.get_tracer(__name__)
        span = tracer.start_span(name)

        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)

        return span

    @staticmethod
    def set_span_attribute(span, key: str, value) -> None:
        """
        Set attribute on span.

        Args:
            span: Span instance
            key: Attribute key
            value: Attribute value
        """
        span.set_attribute(key, value)

    @staticmethod
    def add_span_event(span, name: str, attributes: dict = None) -> None:
        """
        Add event to span.

        Args:
            span: Span instance
            name: Event name
            attributes: Event attributes
        """
        span.add_event(name, attributes=attributes or {})

    @staticmethod
    def record_exception(span, exception: Exception) -> None:
        """
        Record exception in span.

        Args:
            span: Span instance
            exception: Exception to record
        """
        span.record_exception(exception)
        span.set_attribute("error", True)


def setup_tracing(
    service_name: str,
    jaeger_host: str = None,
    jaeger_port: int = None,
    sample_rate: float = 1.0,
) -> TracingProvider:
    """
    Setup distributed tracing for microservice.

    Args:
        service_name: Service name
        jaeger_host: Jaeger host (uses env var if not provided)
        jaeger_port: Jaeger port (uses env var if not provided)
        sample_rate: Trace sampling rate

    Returns:
        Configured TracingProvider instance
    """
    # Get Jaeger config from environment or use defaults
    jaeger_host = jaeger_host or os.getenv("JAEGER_HOST", "localhost")
    jaeger_port = jaeger_port or int(os.getenv("JAEGER_PORT", "6831"))

    config = TracingConfig(
        service_name=service_name,
        jaeger_host=jaeger_host,
        jaeger_port=jaeger_port,
        sample_rate=sample_rate,
        environment=os.getenv("ENVIRONMENT", "development"),
    )

    provider = TracingProvider(config)
    provider.setup()

    return provider


# Global tracer instance
_global_tracer_provider: Optional[TracingProvider] = None


def initialize_tracing(service_name: str) -> TracingProvider:
    """
    Initialize global tracing provider.

    Args:
        service_name: Service name

    Returns:
        TracingProvider instance
    """
    global _global_tracer_provider
    _global_tracer_provider = setup_tracing(service_name)
    return _global_tracer_provider


def get_tracer() -> trace.Tracer:
    """
    Get global tracer.

    Returns:
        Tracer instance

    Raises:
        RuntimeError if not initialized
    """
    if _global_tracer_provider is None:
        raise RuntimeError(
            "Tracing not initialized. Call initialize_tracing() first."
        )
    return _global_tracer_provider.tracer


# Example usage
TRACING_EXAMPLE = """
from fastapi import FastAPI
from opentelemetry_setup import initialize_tracing, get_tracer

# Initialize tracing
tracing = initialize_tracing("my-service")

# Instrument FastAPI
app = FastAPI()
tracing.instrument_fastapi(app)

# Use tracer in code
tracer = get_tracer()

@app.get("/api/data")
async def get_data():
    with tracer.start_as_current_span("process_data") as span:
        span.set_attribute("user_id", 123)
        # Process data
        result = fetch_from_db()
        span.add_event("data_fetched", {"count": len(result)})
        return result
"""
