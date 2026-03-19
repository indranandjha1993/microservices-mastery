"""Prometheus metrics collection for microservices."""

from typing import Callable, Optional

from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    Summary,
    generate_latest,
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
)


class PrometheusMetrics:
    """Prometheus metrics collection."""

    def __init__(self, app_name: str, registry: Optional[CollectorRegistry] = None):
        """
        Initialize Prometheus metrics.

        Args:
            app_name: Application name for metric labels
            registry: Optional custom registry
        """
        self.app_name = app_name
        self.registry = registry

        # HTTP Request Metrics
        self.request_count = Counter(
            "http_requests_total",
            "Total HTTP requests",
            ["method", "endpoint", "status"],
            registry=registry,
        )

        self.request_duration = Histogram(
            "http_request_duration_seconds",
            "HTTP request duration in seconds",
            ["method", "endpoint"],
            buckets=(0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0),
            registry=registry,
        )

        self.request_size = Histogram(
            "http_request_size_bytes",
            "HTTP request size in bytes",
            ["method", "endpoint"],
            registry=registry,
        )

        self.response_size = Histogram(
            "http_response_size_bytes",
            "HTTP response size in bytes",
            ["method", "endpoint"],
            registry=registry,
        )

        # Error Metrics
        self.error_count = Counter(
            "errors_total",
            "Total errors",
            ["error_type", "endpoint"],
            registry=registry,
        )

        self.error_rate = Gauge(
            "error_rate",
            "Error rate (5xx errors / total requests)",
            ["endpoint"],
            registry=registry,
        )

        # Business Metrics
        self.active_connections = Gauge(
            "active_connections",
            "Number of active connections",
            registry=registry,
        )

        self.queue_depth = Gauge(
            "queue_depth",
            "Queue depth for async tasks",
            ["queue_name"],
            registry=registry,
        )

        self.database_query_duration = Histogram(
            "database_query_duration_seconds",
            "Database query duration in seconds",
            ["operation", "table"],
            buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0),
            registry=registry,
        )

        self.database_connection_pool = Gauge(
            "database_connection_pool_connections",
            "Database connection pool metrics",
            ["state"],  # available, in_use, total
            registry=registry,
        )

        # Cache Metrics
        self.cache_hit = Counter(
            "cache_hits_total",
            "Total cache hits",
            ["cache_name"],
            registry=registry,
        )

        self.cache_miss = Counter(
            "cache_misses_total",
            "Total cache misses",
            ["cache_name"],
            registry=registry,
        )

        self.cache_size = Gauge(
            "cache_size_bytes",
            "Cache size in bytes",
            ["cache_name"],
            registry=registry,
        )

        # System Metrics
        self.system_uptime = Gauge(
            "system_uptime_seconds",
            "System uptime in seconds",
            registry=registry,
        )

        self.system_memory_usage = Gauge(
            "system_memory_usage_bytes",
            "System memory usage in bytes",
            ["type"],  # heapUsed, heapTotal, external, rss
            registry=registry,
        )

    def record_request(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        duration_seconds: float,
        request_size: int = 0,
        response_size: int = 0,
    ) -> None:
        """
        Record HTTP request metrics.

        Args:
            method: HTTP method
            endpoint: Request endpoint
            status_code: Response status code
            duration_seconds: Request duration in seconds
            request_size: Request body size in bytes
            response_size: Response body size in bytes
        """
        self.request_count.labels(
            method=method,
            endpoint=endpoint,
            status=status_code,
        ).inc()

        self.request_duration.labels(
            method=method,
            endpoint=endpoint,
        ).observe(duration_seconds)

        if request_size > 0:
            self.request_size.labels(
                method=method,
                endpoint=endpoint,
            ).observe(request_size)

        if response_size > 0:
            self.response_size.labels(
                method=method,
                endpoint=endpoint,
            ).observe(response_size)

    def record_error(
        self,
        error_type: str,
        endpoint: str,
    ) -> None:
        """
        Record error metrics.

        Args:
            error_type: Type of error
            endpoint: Request endpoint
        """
        self.error_count.labels(
            error_type=error_type,
            endpoint=endpoint,
        ).inc()

    def set_error_rate(
        self,
        endpoint: str,
        error_rate: float,
    ) -> None:
        """
        Set error rate for endpoint.

        Args:
            endpoint: Request endpoint
            error_rate: Error rate (0-1)
        """
        self.error_rate.labels(endpoint=endpoint).set(error_rate)

    def set_active_connections(self, count: int) -> None:
        """Set active connection count."""
        self.active_connections.set(count)

    def set_queue_depth(self, queue_name: str, depth: int) -> None:
        """Set queue depth."""
        self.queue_depth.labels(queue_name=queue_name).set(depth)

    def record_db_query(
        self,
        operation: str,
        table: str,
        duration_seconds: float,
    ) -> None:
        """
        Record database query metrics.

        Args:
            operation: Database operation (SELECT, INSERT, etc)
            table: Table name
            duration_seconds: Query duration
        """
        self.database_query_duration.labels(
            operation=operation,
            table=table,
        ).observe(duration_seconds)

    def set_db_connection_pool(
        self,
        available: int,
        in_use: int,
        total: int,
    ) -> None:
        """
        Set database connection pool metrics.

        Args:
            available: Available connections
            in_use: Connections in use
            total: Total connections
        """
        self.database_connection_pool.labels(state="available").set(
            available
        )
        self.database_connection_pool.labels(state="in_use").set(in_use)
        self.database_connection_pool.labels(state="total").set(total)

    def record_cache_hit(self, cache_name: str) -> None:
        """Record cache hit."""
        self.cache_hit.labels(cache_name=cache_name).inc()

    def record_cache_miss(self, cache_name: str) -> None:
        """Record cache miss."""
        self.cache_miss.labels(cache_name=cache_name).inc()

    def set_cache_size(self, cache_name: str, size_bytes: int) -> None:
        """Set cache size."""
        self.cache_size.labels(cache_name=cache_name).set(size_bytes)

    def get_cache_hit_rate(self, cache_name: str) -> float:
        """
        Get cache hit rate.

        Args:
            cache_name: Cache name

        Returns:
            Hit rate (0-1)
        """
        hits = self.cache_hit.labels(cache_name=cache_name)._value.get()
        misses = self.cache_miss.labels(cache_name=cache_name)._value.get()
        total = hits + misses
        if total == 0:
            return 0.0
        return hits / total

    def set_uptime(self, uptime_seconds: float) -> None:
        """Set system uptime."""
        self.system_uptime.set(uptime_seconds)

    def set_memory_usage(
        self,
        heap_used: int = None,
        heap_total: int = None,
        external: int = None,
        rss: int = None,
    ) -> None:
        """
        Set memory usage metrics.

        Args:
            heap_used: Used heap memory in bytes
            heap_total: Total heap memory in bytes
            external: External memory in bytes
            rss: Resident set size in bytes
        """
        if heap_used is not None:
            self.system_memory_usage.labels(type="heapUsed").set(
                heap_used
            )
        if heap_total is not None:
            self.system_memory_usage.labels(type="heapTotal").set(
                heap_total
            )
        if external is not None:
            self.system_memory_usage.labels(type="external").set(
                external
            )
        if rss is not None:
            self.system_memory_usage.labels(type="rss").set(rss)

    def get_metrics(self) -> bytes:
        """
        Get all metrics in Prometheus format.

        Returns:
            Metrics in Prometheus text format
        """
        return generate_latest(self.registry)

    def get_content_type(self) -> str:
        """Get content type for metrics endpoint."""
        return CONTENT_TYPE_LATEST


# Global metrics instance
_global_metrics: Optional[PrometheusMetrics] = None


def initialize_metrics(app_name: str) -> PrometheusMetrics:
    """
    Initialize global metrics instance.

    Args:
        app_name: Application name

    Returns:
        Metrics instance
    """
    global _global_metrics
    _global_metrics = PrometheusMetrics(app_name)
    return _global_metrics


def get_metrics() -> PrometheusMetrics:
    """
    Get global metrics instance.

    Returns:
        Metrics instance

    Raises:
        RuntimeError if metrics not initialized
    """
    if _global_metrics is None:
        raise RuntimeError("Metrics not initialized. Call initialize_metrics() first.")
    return _global_metrics
