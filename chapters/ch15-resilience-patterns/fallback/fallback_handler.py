"""Fallback pattern for graceful degradation."""

import asyncio
import logging
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class FallbackException(Exception):
    """Exception raised when fallback fails."""

    pass


class FallbackHandler:
    """Handles fallback strategies for failed operations."""

    def __init__(
        self,
        name: str,
        primary_fn: Callable,
        fallback_fn: Optional[Callable] = None,
        fallback_value: Optional[Any] = None,
    ):
        """
        Initialize fallback handler.

        Args:
            name: Handler name
            primary_fn: Primary async function
            fallback_fn: Fallback async function
            fallback_value: Static fallback value
        """
        self.name = name
        self.primary_fn = primary_fn
        self.fallback_fn = fallback_fn
        self.fallback_value = fallback_value

        if not fallback_fn and fallback_value is None:
            raise ValueError("Must provide either fallback_fn or fallback_value")

    async def execute(self, *args, **kwargs) -> Any:
        """
        Execute with fallback.

        Args:
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Result from primary or fallback

        Raises:
            FallbackException: If all fallbacks fail
        """
        try:
            logger.debug(f"Executing primary function for '{self.name}'")
            result = await self.primary_fn(*args, **kwargs)
            logger.debug(f"Primary function succeeded for '{self.name}'")
            return result
        except Exception as primary_error:
            logger.warning(
                f"Primary function failed for '{self.name}': {primary_error}. "
                f"Attempting fallback..."
            )

            # Try fallback function if available
            if self.fallback_fn:
                try:
                    logger.debug(f"Executing fallback function for '{self.name}'")
                    result = await self.fallback_fn(*args, **kwargs)
                    logger.info(
                        f"Fallback function succeeded for '{self.name}'"
                    )
                    return result
                except Exception as fallback_error:
                    logger.error(
                        f"Fallback function also failed for '{self.name}': {fallback_error}"
                    )

                    # Fall through to static value
                    if self.fallback_value is not None:
                        logger.info(
                            f"Using static fallback value for '{self.name}'"
                        )
                        return self.fallback_value

                    raise FallbackException(
                        f"Primary and fallback functions both failed for '{self.name}'",
                    ) from fallback_error

            # Use static fallback value
            if self.fallback_value is not None:
                logger.info(f"Using static fallback value for '{self.name}'")
                return self.fallback_value

            raise FallbackException(
                f"No fallback available for '{self.name}'",
            ) from primary_error


class CachedFallback:
    """Fallback using cached values."""

    def __init__(
        self,
        name: str,
        primary_fn: Callable,
        cache_ttl_seconds: int = 3600,
    ):
        """
        Initialize cached fallback.

        Args:
            name: Fallback name
            primary_fn: Primary async function
            cache_ttl_seconds: Cache time-to-live in seconds
        """
        self.name = name
        self.primary_fn = primary_fn
        self.cache_ttl_seconds = cache_ttl_seconds
        self.cache: Optional[Any] = None
        self.cache_time: Optional[float] = None

    async def execute(self, *args, **kwargs) -> Any:
        """
        Execute with cache fallback.

        Args:
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Fresh result or cached fallback
        """
        try:
            result = await self.primary_fn(*args, **kwargs)
            # Update cache on success
            import time

            self.cache = result
            self.cache_time = time.time()
            return result
        except Exception as e:
            logger.warning(
                f"Primary function failed for '{self.name}'. "
                f"Attempting cache fallback..."
            )

            if self.cache is not None:
                import time

                cache_age = time.time() - self.cache_time
                logger.info(
                    f"Using cached fallback for '{self.name}' "
                    f"(age: {cache_age:.1f}s, TTL: {self.cache_ttl_seconds}s)"
                )
                return self.cache

            logger.error(f"No cache available for '{self.name}'")
            raise


class CircuitBreakerWithFallback:
    """Circuit breaker with fallback strategy."""

    def __init__(
        self,
        name: str,
        primary_fn: Callable,
        fallback_fn: Callable,
        failure_threshold: int = 5,
        timeout_seconds: float = 60.0,
    ):
        """
        Initialize circuit breaker with fallback.

        Args:
            name: Handler name
            primary_fn: Primary async function
            fallback_fn: Fallback async function
            failure_threshold: Failures before opening circuit
            timeout_seconds: Timeout before attempting recovery
        """
        self.name = name
        self.primary_fn = primary_fn
        self.fallback_fn = fallback_fn
        self.failure_threshold = failure_threshold
        self.timeout_seconds = timeout_seconds

        self.failure_count = 0
        self.circuit_open = False
        self.last_failure_time = None

    async def execute(self, *args, **kwargs) -> Any:
        """
        Execute with circuit breaker and fallback.

        Args:
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Result from primary or fallback
        """
        import time

        # Check if circuit should be reset
        if self.circuit_open and self.last_failure_time:
            time_since_failure = time.time() - self.last_failure_time
            if time_since_failure > self.timeout_seconds:
                logger.info(f"Attempting to reset circuit for '{self.name}'")
                self.circuit_open = False
                self.failure_count = 0

        # Use fallback if circuit is open
        if self.circuit_open:
            logger.warning(
                f"Circuit is open for '{self.name}'. Using fallback..."
            )
            try:
                return await self.fallback_fn(*args, **kwargs)
            except Exception as e:
                logger.error(
                    f"Fallback also failed for '{self.name}': {e}"
                )
                raise

        # Try primary function
        try:
            result = await self.primary_fn(*args, **kwargs)
            # Reset failure count on success
            self.failure_count = 0
            return result
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()

            if self.failure_count >= self.failure_threshold:
                logger.error(
                    f"Failure threshold reached for '{self.name}'. "
                    f"Opening circuit..."
                )
                self.circuit_open = True

            logger.warning(
                f"Primary function failed for '{self.name}'. "
                f"Using fallback... (failures: {self.failure_count})"
            )

            try:
                return await self.fallback_fn(*args, **kwargs)
            except Exception as fallback_error:
                logger.error(
                    f"Fallback also failed for '{self.name}': {fallback_error}"
                )
                raise


def with_fallback(
    fallback_value: Any,
) -> Callable:
    """
    Decorator for function with fallback value.

    Args:
        fallback_value: Value to return on failure

    Returns:
        Decorator function
    """

    def decorator(func: Callable) -> Callable:
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                logger.warning(
                    f"{func.__name__} failed: {e}. "
                    f"Using fallback value..."
                )
                return fallback_value

        return wrapper

    return decorator


# Example usage
FALLBACK_EXAMPLE = """
from fallback_handler import FallbackHandler, CachedFallback, with_fallback

# Using static fallback
async def fetch_recommendations():
    handler = FallbackHandler(
        name="recommendations",
        primary_fn=lambda: client.get("/recommendations"),
        fallback_value={"items": []},
    )
    return await handler.execute()

# Using cached fallback
cached_fallback = CachedFallback(
    name="user_profile",
    primary_fn=lambda uid: db.get_user(uid),
)
profile = await cached_fallback.execute(user_id=123)

# Using decorator
@with_fallback(fallback_value={"status": "unknown"})
async def get_service_status():
    return await service.get_status()
"""
