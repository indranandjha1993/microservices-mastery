"""Prometheus middleware for FastAPI."""

import time
from typing import Callable

from fastapi import Request, Response
from .prometheus_metrics import get_metrics


class PrometheusMiddleware:
    """Middleware for collecting Prometheus metrics."""

    def __init__(
        self,
        app,
        metrics=None,
        skip_paths: list[str] = None,
    ):
        """
        Initialize middleware.

        Args:
            app: ASGI application
            metrics: PrometheusMetrics instance
            skip_paths: Paths to skip metrics collection
        """
        self.app = app
        self.metrics = metrics or get_metrics()
        self.skip_paths = skip_paths or ["/metrics", "/health"]

    def _should_skip_path(self, path: str) -> bool:
        """Check if path should be skipped."""
        return any(path.startswith(skip) for skip in self.skip_paths)

    async def __call__(self, scope, receive, send):
        """Collect metrics for request."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "")

        # Skip metrics for certain paths
        if self._should_skip_path(path):
            await self.app(scope, receive, send)
            return

        # Normalize path for metrics (remove IDs)
        endpoint = self._normalize_path(path)

        # Track request
        start_time = time.time()
        status_code = 500

        async def send_wrapper(message):
            """Capture response status."""
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            # Record metrics
            duration = time.time() - start_time
            self.metrics.record_request(
                method=method,
                endpoint=endpoint,
                status_code=status_code,
                duration_seconds=duration,
            )

    @staticmethod
    def _normalize_path(path: str) -> str:
        """
        Normalize path for metrics (remove IDs and UUIDs).

        Args:
            path: Request path

        Returns:
            Normalized path
        """
        import re

        # Replace UUIDs and numeric IDs with placeholders
        normalized = re.sub(
            r"/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            "/{uuid}",
            path,
            flags=re.IGNORECASE,
        )
        normalized = re.sub(r"/\d+(?=/|$)", "/{id}", normalized)

        return normalized


class RequestTimingMiddleware:
    """Middleware for tracking request timing."""

    def __init__(
        self,
        app,
        slow_threshold_ms: int = 1000,
    ):
        """
        Initialize middleware.

        Args:
            app: ASGI application
            slow_threshold_ms: Threshold for slow requests in milliseconds
        """
        self.app = app
        self.slow_threshold_ms = slow_threshold_ms

    async def __call__(self, scope, receive, send):
        """Track request timing."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        import logging

        logger = logging.getLogger(__name__)
        path = scope.get("path", "")
        method = scope.get("method", "")

        start_time = time.time()
        status_code = 200

        async def send_wrapper(message):
            """Capture response status."""
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            duration_ms = (time.time() - start_time) * 1000

            # Log slow requests
            if duration_ms > self.slow_threshold_ms:
                logger.warning(
                    f"Slow request: {method} {path} took {duration_ms:.0f}ms",
                    extra={
                        "status_code": status_code,
                        "duration_ms": int(duration_ms),
                    },
                )


class MetricsEndpoint:
    """Endpoint for exposing Prometheus metrics."""

    def __init__(self, metrics=None):
        """
        Initialize metrics endpoint.

        Args:
            metrics: PrometheusMetrics instance
        """
        self.metrics = metrics or get_metrics()

    async def __call__(self, request: Request) -> Response:
        """Handle metrics endpoint request."""
        metrics_data = self.metrics.get_metrics()
        return Response(
            content=metrics_data,
            media_type=self.metrics.get_content_type(),
        )


def setup_prometheus_middleware(app, skip_paths: list[str] = None):
    """
    Setup Prometheus middleware for FastAPI app.

    Args:
        app: FastAPI application
        skip_paths: Paths to skip metrics
    """
    # Add middleware in reverse order (last added is first called)
    app.add_middleware(RequestTimingMiddleware)
    app.add_middleware(
        PrometheusMiddleware,
        skip_paths=skip_paths,
    )


def create_metrics_route(app):
    """
    Create metrics endpoint route.

    Args:
        app: FastAPI application
    """
    endpoint = MetricsEndpoint()

    @app.get("/metrics")
    async def metrics(request: Request) -> Response:
        """Prometheus metrics endpoint."""
        return await endpoint(request)
