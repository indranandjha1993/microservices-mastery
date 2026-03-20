"""Semaphore-based bulkhead pattern for resource isolation."""

import asyncio
import logging
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class BulkheadException(Exception):
    """Exception raised when bulkhead is at capacity."""

    pass


class SemaphoreBulkhead:
    """Semaphore-based bulkhead for concurrent request limiting."""

    def __init__(
        self,
        name: str,
        max_concurrent: int = 10,
        max_queue_size: int = 100,
        timeout_seconds: float = 30.0,
    ):
        """
        Initialize semaphore bulkhead.

        Args:
            name: Bulkhead name
            max_concurrent: Maximum concurrent requests
            max_queue_size: Maximum queued requests
            timeout_seconds: Request timeout
        """
        self.name = name
        self.max_concurrent = max_concurrent
        self.max_queue_size = max_queue_size
        self.timeout_seconds = timeout_seconds

        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.queued_count = 0
        self.active_count = 0

    async def execute(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute function with bulkhead protection.

        Args:
            func: Async function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Function result

        Raises:
            BulkheadException: If queue is full
            asyncio.TimeoutError: If timeout is exceeded
        """
        # Check queue size
        if self.queued_count >= self.max_queue_size:
            raise BulkheadException(
                f"Bulkhead '{self.name}' queue is full "
                f"({self.queued_count}/{self.max_queue_size})"
            )

        self.queued_count += 1

        try:
            async with asyncio.timeout(self.timeout_seconds):
                async with self.semaphore:
                    self.active_count += 1
                    try:
                        logger.debug(
                            f"Bulkhead '{self.name}': "
                            f"active={self.active_count}, "
                            f"queued={self.queued_count}"
                        )
                        return await func(*args, **kwargs)
                    finally:
                        self.active_count -= 1
        finally:
            self.queued_count -= 1

    def __call__(self, func: Callable) -> Callable:
        """Decorator for bulkhead."""

        async def wrapper(*args, **kwargs):
            return await self.execute(func, *args, **kwargs)

        return wrapper

    def get_metrics(self) -> dict:
        """Get bulkhead metrics."""
        return {
            "name": self.name,
            "max_concurrent": self.max_concurrent,
            "active_count": self.active_count,
            "queued_count": self.queued_count,
            "utilization": self.active_count / self.max_concurrent,
        }


class BulkheadRegistry:
    """Registry of bulkheads for monitoring."""

    def __init__(self):
        """Initialize registry."""
        self.bulkheads: dict[str, SemaphoreBulkhead] = {}

    def create_bulkhead(
        self,
        name: str,
        max_concurrent: int = 10,
        max_queue_size: int = 100,
    ) -> SemaphoreBulkhead:
        """Create and register a bulkhead."""
        bulkhead = SemaphoreBulkhead(
            name=name,
            max_concurrent=max_concurrent,
            max_queue_size=max_queue_size,
        )
        self.bulkheads[name] = bulkhead
        return bulkhead

    def get(self, name: str) -> Optional[SemaphoreBulkhead]:
        """Get bulkhead by name."""
        return self.bulkheads.get(name)

    def get_all_metrics(self) -> dict:
        """Get metrics for all bulkheads."""
        return {
            name: bulkhead.get_metrics()
            for name, bulkhead in self.bulkheads.items()
        }

    def get_overloaded(self) -> list[str]:
        """Get list of overloaded bulkheads."""
        return [
            name
            for name, bulkhead in self.bulkheads.items()
            if bulkhead.get_metrics()["utilization"] > 0.8
        ]


# Global registry
_global_registry = BulkheadRegistry()


def get_bulkhead_registry() -> BulkheadRegistry:
    """Get global bulkhead registry."""
    return _global_registry


# Example usage
BULKHEAD_EXAMPLE = """
import asyncio
from semaphore_bulkhead import SemaphoreBulkhead, get_bulkhead_registry

# Create bulkhead
bulkhead = SemaphoreBulkhead(
    name="database",
    max_concurrent=10,
    max_queue_size=100,
)

# Use directly
async def fetch_data():
    return await bulkhead.execute(db.query, "SELECT * FROM users")

# Use as decorator
@bulkhead
async def get_user(user_id: int):
    return await db.get_user(user_id)

# Monitor
registry = get_bulkhead_registry()
registry.create_bulkhead("api", max_concurrent=20)
metrics = registry.get_all_metrics()
print(metrics)
"""
