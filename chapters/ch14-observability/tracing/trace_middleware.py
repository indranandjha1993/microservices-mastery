"""Middleware for automatic trace span creation in FastAPI."""

import time
from typing import Callable, Optional

from opentelemetry import trace


class TraceMiddleware:
    """Middleware for creating traces for HTTP requests."""

    def __init__(
        self,
        app,
        tracer: Optional[trace.Tracer] = None,
        skip_paths: list[str] = None,
    ):
        """
        Initialize trace middleware.

        Args:
            app: ASGI application
            tracer: OpenTelemetry tracer
            skip_paths: Paths to skip tracing
        """
        self.app = app
        self.tracer = tracer or trace.get_tracer(__name__)
        self.skip_paths = skip_paths or ["/health", "/metrics"]

    def _should_skip_path(self, path: str) -> bool:
        """Check if path should be skipped."""
        return any(path.startswith(skip) for skip in self.skip_paths)

    async def __call__(self, scope, receive, send):
        """Create span for request."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "")

        # Skip tracing for certain paths
        if self._should_skip_path(path):
            await self.app(scope, receive, send)
            return

        # Extract trace context from headers
        headers = dict(scope.get("headers", []))
        trace_id = headers.get(b"x-trace-id", b"").decode()
        span_id = headers.get(b"x-span-id", b"").decode()

        # Create span for request
        span_name = f"{method} {self._normalize_path(path)}"
        with self.tracer.start_as_current_span(span_name) as span:
            # Set span attributes
            span.set_attribute("http.method", method)
            span.set_attribute("http.url", path)
            span.set_attribute("http.target", path)

            if trace_id:
                span.set_attribute("trace_id", trace_id)
            if span_id:
                span.set_attribute("span_id", span_id)

            # Extract client info
            client = scope.get("client")
            if client:
                span.set_attribute("http.client_ip", client[0])

            # Extract query string
            query_string = scope.get("query_string", b"").decode()
            if query_string:
                span.set_attribute("http.query_string", query_string)

            status_code = 500

            async def send_wrapper(message):
                """Capture response status."""
                nonlocal status_code
                if message["type"] == "http.response.start":
                    status_code = message["status"]
                    span.set_attribute("http.status_code", status_code)
                await send(message)

            try:
                await self.app(scope, receive, send_wrapper)
            except Exception as e:
                span.set_attribute("error", True)
                span.record_exception(e)
                raise

    @staticmethod
    def _normalize_path(path: str) -> str:
        """Normalize path for span naming."""
        import re

        # Replace UUIDs and IDs with placeholders
        normalized = re.sub(
            r"/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            "/{uuid}",
            path,
            flags=re.IGNORECASE,
        )
        normalized = re.sub(r"/\d+(?=/|$)", "/{id}", normalized)

        return normalized


class ErrorTraceMiddleware:
    """Middleware for tracing error responses."""

    def __init__(self, app, tracer: Optional[trace.Tracer] = None):
        """
        Initialize error trace middleware.

        Args:
            app: ASGI application
            tracer: OpenTelemetry tracer
        """
        self.app = app
        self.tracer = tracer or trace.get_tracer(__name__)

    async def __call__(self, scope, receive, send):
        """Trace error responses."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        status_code = 200

        async def send_wrapper(message):
            """Capture and potentially trace response."""
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]

                # Log error status codes in trace
                if status_code >= 400:
                    current_span = trace.get_current_span()
                    current_span.add_event(
                        "http_error",
                        {
                            "status_code": status_code,
                            "error_class": self._get_error_class(status_code),
                        },
                    )

            await send(message)

        await self.app(scope, receive, send_wrapper)

    @staticmethod
    def _get_error_class(status_code: int) -> str:
        """Get error class from status code."""
        if 400 <= status_code < 500:
            return "client_error"
        elif status_code >= 500:
            return "server_error"
        return "unknown"


class PerformanceTraceMiddleware:
    """Middleware for tracing performance-related events."""

    def __init__(
        self,
        app,
        tracer: Optional[trace.Tracer] = None,
        slow_threshold_ms: int = 1000,
    ):
        """
        Initialize performance trace middleware.

        Args:
            app: ASGI application
            tracer: OpenTelemetry tracer
            slow_threshold_ms: Threshold for slow requests
        """
        self.app = app
        self.tracer = tracer or trace.get_tracer(__name__)
        self.slow_threshold_ms = slow_threshold_ms

    async def __call__(self, scope, receive, send):
        """Trace performance metrics."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start_time = time.time()

        async def send_wrapper(message):
            """Trace performance on response."""
            if message["type"] == "http.response.start":
                duration_ms = (time.time() - start_time) * 1000
                current_span = trace.get_current_span()

                current_span.set_attribute(
                    "http.duration_ms",
                    int(duration_ms),
                )

                # Add event for slow requests
                if duration_ms > self.slow_threshold_ms:
                    current_span.add_event(
                        "slow_request",
                        {
                            "duration_ms": int(duration_ms),
                            "threshold_ms": self.slow_threshold_ms,
                        },
                    )

            await send(message)

        await self.app(scope, receive, send_wrapper)


def setup_tracing_middleware(app, skip_paths: list[str] = None) -> None:
    """
    Setup all tracing middleware.

    Args:
        app: FastAPI application
        skip_paths: Paths to skip tracing
    """
    # Add middleware in reverse order
    app.add_middleware(PerformanceTraceMiddleware)
    app.add_middleware(ErrorTraceMiddleware)
    app.add_middleware(
        TraceMiddleware,
        skip_paths=skip_paths,
    )
