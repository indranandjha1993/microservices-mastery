"""Retry pattern with exponential backoff and jitter."""

import asyncio
import logging
import random
from typing import Any, Callable, Optional, Type, Union

logger = logging.getLogger(__name__)


class RetryException(Exception):
    """Exception raised when all retries are exhausted."""

    def __init__(self, message: str, last_exception: Exception):
        """Initialize retry exception."""
        super().__init__(message)
        self.last_exception = last_exception


class RetryConfig:
    """Configuration for retry behavior."""

    def __init__(
        self,
        max_attempts: int = 3,
        initial_delay_seconds: float = 1.0,
        max_delay_seconds: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True,
        retryable_exceptions: Optional[list[Type[Exception]]] = None,
    ):
        """
        Initialize retry configuration.

        Args:
            max_attempts: Maximum number of attempts
            initial_delay_seconds: Initial backoff delay
            max_delay_seconds: Maximum backoff delay
            exponential_base: Base for exponential backoff
            jitter: Whether to add random jitter
            retryable_exceptions: Exception types to retry on
        """
        self.max_attempts = max_attempts
        self.initial_delay_seconds = initial_delay_seconds
        self.max_delay_seconds = max_delay_seconds
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.retryable_exceptions = retryable_exceptions or [Exception]

    def get_delay(self, attempt: int) -> float:
        """
        Calculate delay for attempt with exponential backoff.

        Args:
            attempt: Attempt number (0-indexed)

        Returns:
            Delay in seconds
        """
        delay = self.initial_delay_seconds * (
            self.exponential_base ** attempt
        )
        delay = min(delay, self.max_delay_seconds)

        if self.jitter:
            # Add random jitter (full jitter algorithm)
            delay = random.uniform(0, delay)

        return delay

    def should_retry(self, exception: Exception) -> bool:
        """
        Check if exception is retryable.

        Args:
            exception: Exception to check

        Returns:
            True if retryable
        """
        return any(
            isinstance(exception, exc_type)
            for exc_type in self.retryable_exceptions
        )


class Retry:
    """Retry decorator with exponential backoff."""

    def __init__(self, config: Optional[RetryConfig] = None):
        """
        Initialize retry decorator.

        Args:
            config: Retry configuration
        """
        self.config = config or RetryConfig()

    def __call__(self, func: Callable) -> Callable:
        """Apply retry decorator."""

        async def async_wrapper(*args, **kwargs):
            return await self._retry_async(func, *args, **kwargs)

        def sync_wrapper(*args, **kwargs):
            return self._retry_sync(func, *args, **kwargs)

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    def _retry_sync(self, func: Callable, *args, **kwargs) -> Any:
        """
        Retry synchronous function.

        Args:
            func: Function to call
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Function result

        Raises:
            RetryException: If all retries exhausted
        """
        last_exception = None

        for attempt in range(self.config.max_attempts):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if not self.config.should_retry(e):
                    raise

                last_exception = e

                if attempt < self.config.max_attempts - 1:
                    delay = self.config.get_delay(attempt)
                    logger.warning(
                        f"Retry attempt {attempt + 1}/{self.config.max_attempts} "
                        f"failed with {type(e).__name__}: {str(e)}. "
                        f"Retrying in {delay:.2f}s..."
                    )
                    import time

                    time.sleep(delay)

        raise RetryException(
            f"Failed after {self.config.max_attempts} attempts",
            last_exception,
        )

    async def _retry_async(self, func: Callable, *args, **kwargs) -> Any:
        """
        Retry async function.

        Args:
            func: Async function to call
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Function result

        Raises:
            RetryException: If all retries exhausted
        """
        last_exception = None

        for attempt in range(self.config.max_attempts):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                if not self.config.should_retry(e):
                    raise

                last_exception = e

                if attempt < self.config.max_attempts - 1:
                    delay = self.config.get_delay(attempt)
                    logger.warning(
                        f"Retry attempt {attempt + 1}/{self.config.max_attempts} "
                        f"failed with {type(e).__name__}: {str(e)}. "
                        f"Retrying in {delay:.2f}s..."
                    )
                    await asyncio.sleep(delay)

        raise RetryException(
            f"Failed after {self.config.max_attempts} attempts",
            last_exception,
        )


def retry(
    max_attempts: int = 3,
    initial_delay_seconds: float = 1.0,
    max_delay_seconds: float = 60.0,
    retryable_exceptions: Optional[list[Type[Exception]]] = None,
) -> Callable:
    """
    Retry decorator factory.

    Args:
        max_attempts: Maximum number of attempts
        initial_delay_seconds: Initial backoff delay
        max_delay_seconds: Maximum backoff delay
        retryable_exceptions: Exception types to retry on

    Returns:
        Decorator function
    """

    def decorator(func: Callable) -> Callable:
        config = RetryConfig(
            max_attempts=max_attempts,
            initial_delay_seconds=initial_delay_seconds,
            max_delay_seconds=max_delay_seconds,
            retryable_exceptions=retryable_exceptions,
        )
        return Retry(config)(func)

    return decorator


# Example usage
RETRY_EXAMPLE = """
from retry_decorator import retry, RetryConfig

# Using decorator
@retry(max_attempts=3, initial_delay_seconds=1.0)
async def fetch_data():
    # This will retry with exponential backoff if it fails
    response = await client.get("https://api.example.com/data")
    return response.json()

# Using class with custom config
config = RetryConfig(
    max_attempts=5,
    initial_delay_seconds=0.5,
    max_delay_seconds=30.0,
    retryable_exceptions=[ConnectionError, TimeoutError],
)

retry_handler = Retry(config)

@retry_handler
async def call_service():
    return await service.do_something()
"""
