"""Timeout pattern implementation for microservices."""

import asyncio
import logging
from functools import wraps
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class TimeoutException(Exception):
    """Exception raised when operation times out."""

    def __init__(self, message: str, timeout_seconds: float):
        """Initialize timeout exception."""
        super().__init__(message)
        self.timeout_seconds = timeout_seconds


class TimeoutHandler:
    """Handles operation timeouts."""

    def __init__(
        self,
        timeout_seconds: float = 30.0,
        on_timeout: Optional[Callable] = None,
    ):
        """
        Initialize timeout handler.

        Args:
            timeout_seconds: Timeout duration
            on_timeout: Callback on timeout
        """
        self.timeout_seconds = timeout_seconds
        self.on_timeout = on_timeout

    async def execute_with_timeout(
        self,
        coro,
        timeout_seconds: Optional[float] = None,
    ) -> Any:
        """
        Execute coroutine with timeout.

        Args:
            coro: Coroutine to execute
            timeout_seconds: Custom timeout (uses default if None)

        Returns:
            Coroutine result

        Raises:
            TimeoutException: If timeout exceeded
        """
        timeout = timeout_seconds or self.timeout_seconds

        try:
            async with asyncio.timeout(timeout):
                return await coro
        except asyncio.TimeoutError:
            logger.error(f"Operation timed out after {timeout}s")

            if self.on_timeout:
                await self.on_timeout()

            raise TimeoutException(
                f"Operation timed out after {timeout} seconds",
                timeout,
            )

    def __call__(self, func: Callable, *args, **kwargs) -> Callable:
        """Decorator for timeout."""

        @wraps(func)
        async def async_wrapper(*a, **kw):
            return await self.execute_with_timeout(
                func(*a, **kw),
                timeout_seconds=kw.pop("timeout_seconds", None),
            )

        return async_wrapper


def with_timeout(
    timeout_seconds: float = 30.0,
) -> Callable:
    """
    Decorator factory for timeout.

    Args:
        timeout_seconds: Timeout duration

    Returns:
        Decorator function
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                async with asyncio.timeout(timeout_seconds):
                    return await func(*args, **kwargs)
            except asyncio.TimeoutError:
                logger.error(
                    f"{func.__name__} timed out after {timeout_seconds}s"
                )
                raise TimeoutException(
                    f"{func.__name__} timed out after {timeout_seconds}s",
                    timeout_seconds,
                )

        return wrapper

    return decorator


class TimeoutContext:
    """Context manager for timeout management."""

    def __init__(self, timeout_seconds: float):
        """
        Initialize timeout context.

        Args:
            timeout_seconds: Timeout duration
        """
        self.timeout_seconds = timeout_seconds
        self.start_time = None
        self.elapsed = 0.0

    async def __aenter__(self):
        """Enter async context."""
        import time

        self.start_time = time.time()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Exit async context."""
        if exc_type is asyncio.TimeoutError:
            logger.error(
                f"Operation timed out after {self.timeout_seconds}s"
            )
            raise TimeoutException(
                f"Operation timed out after {self.timeout_seconds}s",
                self.timeout_seconds,
            )

        import time

        self.elapsed = time.time() - self.start_time

        if self.elapsed > self.timeout_seconds:
            raise TimeoutException(
                f"Operation exceeded timeout ({self.elapsed:.2f}s > {self.timeout_seconds}s)",
                self.timeout_seconds,
            )

    def get_remaining_time(self) -> float:
        """Get remaining time before timeout."""
        import time

        if not self.start_time:
            return self.timeout_seconds

        elapsed = time.time() - self.start_time
        return max(0, self.timeout_seconds - elapsed)


class OperationTimeout:
    """Operation with timeout management."""

    def __init__(
        self,
        name: str,
        timeout_seconds: float = 30.0,
    ):
        """
        Initialize operation.

        Args:
            name: Operation name
            timeout_seconds: Timeout duration
        """
        self.name = name
        self.timeout_seconds = timeout_seconds

    async def run(self, coro) -> Any:
        """
        Run operation with timeout.

        Args:
            coro: Coroutine to run

        Returns:
            Coroutine result

        Raises:
            TimeoutException: On timeout
        """
        try:
            logger.debug(
                f"Starting operation '{self.name}' with timeout {self.timeout_seconds}s"
            )
            async with asyncio.timeout(self.timeout_seconds):
                result = await coro
                logger.debug(f"Operation '{self.name}' completed successfully")
                return result
        except asyncio.TimeoutError:
            logger.error(f"Operation '{self.name}' timed out")
            raise TimeoutException(
                f"Operation '{self.name}' timed out after {self.timeout_seconds}s",
                self.timeout_seconds,
            )


# Example usage
TIMEOUT_EXAMPLE = """
import asyncio
from timeout_handler import with_timeout, TimeoutException, OperationTimeout

# Using decorator
@with_timeout(timeout_seconds=5.0)
async def fetch_data():
    response = await client.get("https://api.example.com/data")
    return response.json()

# Using context manager
async def process_with_timeout():
    try:
        operation = OperationTimeout("fetch_data", timeout_seconds=10.0)
        result = await operation.run(fetch_data())
    except TimeoutException as e:
        print(f"Timeout: {e}")

# Run with asyncio
asyncio.run(process_with_timeout())
"""
