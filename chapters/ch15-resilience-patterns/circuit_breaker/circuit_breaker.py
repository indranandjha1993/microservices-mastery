"""Circuit breaker pattern implementation for microservices."""

import asyncio
import logging
import time
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class CircuitState(str, Enum):
    """Circuit breaker states."""

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreakerException(Exception):
    """Exception raised when circuit is open."""

    pass


class CircuitBreaker:
    """
    Circuit breaker pattern implementation.

    Prevents cascading failures by stopping requests to failing services.
    """

    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout_seconds: int = 60,
        expected_exception: type = Exception,
        success_threshold: int = 2,
    ):
        """
        Initialize circuit breaker.

        Args:
            name: Circuit breaker name
            failure_threshold: Number of failures before opening circuit
            recovery_timeout_seconds: Time to wait before attempting recovery
            expected_exception: Exception type to catch
            success_threshold: Number of successes in half-open before closing
        """
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout_seconds = recovery_timeout_seconds
        self.expected_exception = expected_exception
        self.success_threshold = success_threshold

        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state = CircuitState.CLOSED

    def __call__(self, func: Callable) -> Callable:
        """Decorator for circuit breaker."""

        async def async_wrapper(*args, **kwargs):
            return await self.call_async(func, *args, **kwargs)

        def sync_wrapper(*args, **kwargs):
            return self.call(func, *args, **kwargs)

        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Call function with circuit breaker protection.

        Args:
            func: Function to call
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Function result

        Raises:
            CircuitBreakerException: If circuit is open
            Exception: From wrapped function
        """
        if self.state == CircuitState.OPEN:
            if self._should_attempt_recovery():
                self._transition_to_half_open()
            else:
                raise CircuitBreakerException(
                    f"Circuit breaker '{self.name}' is open"
                )

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise

    async def call_async(self, func: Callable, *args, **kwargs) -> Any:
        """
        Call async function with circuit breaker protection.

        Args:
            func: Async function to call
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Function result

        Raises:
            CircuitBreakerException: If circuit is open
            Exception: From wrapped function
        """
        if self.state == CircuitState.OPEN:
            if self._should_attempt_recovery():
                self._transition_to_half_open()
            else:
                raise CircuitBreakerException(
                    f"Circuit breaker '{self.name}' is open"
                )

        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise

    def _on_success(self) -> None:
        """Handle successful call."""
        self.failure_count = 0

        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self._transition_to_closed()
        elif self.state == CircuitState.CLOSED:
            self.success_count = 0

        logger.debug(
            f"Circuit breaker '{self.name}' success. "
            f"State: {self.state.value}, "
            f"Failures: {self.failure_count}, "
            f"Successes: {self.success_count}"
        )

    def _on_failure(self) -> None:
        """Handle failed call."""
        self.failure_count += 1
        self.last_failure_time = datetime.now(timezone.utc)
        self.success_count = 0

        logger.warning(
            f"Circuit breaker '{self.name}' failure. "
            f"Failure count: {self.failure_count}/{self.failure_threshold}"
        )

        if self.failure_count >= self.failure_threshold:
            self._transition_to_open()

    def _transition_to_open(self) -> None:
        """Transition to open state."""
        self.state = CircuitState.OPEN
        self.last_failure_time = datetime.now(timezone.utc)
        logger.error(
            f"Circuit breaker '{self.name}' is now OPEN. "
            f"Will attempt recovery in {self.recovery_timeout_seconds}s"
        )

    def _transition_to_half_open(self) -> None:
        """Transition to half-open state."""
        self.state = CircuitState.HALF_OPEN
        self.failure_count = 0
        self.success_count = 0
        logger.info(
            f"Circuit breaker '{self.name}' is now HALF-OPEN. "
            f"Testing if service has recovered..."
        )

    def _transition_to_closed(self) -> None:
        """Transition to closed state."""
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        logger.info(
            f"Circuit breaker '{self.name}' is now CLOSED. "
            f"Service has recovered."
        )

    def _should_attempt_recovery(self) -> bool:
        """Check if enough time has passed to attempt recovery."""
        if not self.last_failure_time:
            return True

        time_since_failure = (
            datetime.now(timezone.utc) - self.last_failure_time
        ).total_seconds()

        return time_since_failure >= self.recovery_timeout_seconds

    def get_state(self) -> CircuitState:
        """Get current circuit state."""
        return self.state

    def get_metrics(self) -> dict:
        """Get circuit breaker metrics."""
        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "failure_threshold": self.failure_threshold,
            "success_count": self.success_count,
            "success_threshold": self.success_threshold,
            "last_failure_time": (
                self.last_failure_time.isoformat()
                if self.last_failure_time
                else None
            ),
        }

    def reset(self) -> None:
        """Reset circuit breaker to closed state."""
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        logger.info(f"Circuit breaker '{self.name}' has been reset")


class CircuitBreakerRegistry:
    """Registry of circuit breakers for monitoring."""

    def __init__(self):
        """Initialize registry."""
        self.breakers: dict[str, CircuitBreaker] = {}

    def register(
        self,
        name: str,
        circuit_breaker: CircuitBreaker,
    ) -> None:
        """Register a circuit breaker."""
        self.breakers[name] = circuit_breaker

    def get(self, name: str) -> Optional[CircuitBreaker]:
        """Get a circuit breaker by name."""
        return self.breakers.get(name)

    def get_all_metrics(self) -> dict:
        """Get metrics for all circuit breakers."""
        return {
            name: breaker.get_metrics()
            for name, breaker in self.breakers.items()
        }

    def get_open_breakers(self) -> list[str]:
        """Get list of open circuit breaker names."""
        return [
            name
            for name, breaker in self.breakers.items()
            if breaker.state == CircuitState.OPEN
        ]

    def get_degraded_breakers(self) -> list[str]:
        """Get list of half-open circuit breaker names."""
        return [
            name
            for name, breaker in self.breakers.items()
            if breaker.state == CircuitState.HALF_OPEN
        ]


# Global registry
_global_registry = CircuitBreakerRegistry()


def get_circuit_breaker_registry() -> CircuitBreakerRegistry:
    """Get global circuit breaker registry."""
    return _global_registry


def create_circuit_breaker(
    name: str,
    failure_threshold: int = 5,
    recovery_timeout_seconds: int = 60,
) -> CircuitBreaker:
    """
    Create and register a circuit breaker.

    Args:
        name: Circuit breaker name
        failure_threshold: Number of failures before opening
        recovery_timeout_seconds: Recovery timeout

    Returns:
        CircuitBreaker instance
    """
    breaker = CircuitBreaker(
        name=name,
        failure_threshold=failure_threshold,
        recovery_timeout_seconds=recovery_timeout_seconds,
    )
    _global_registry.register(name, breaker)
    return breaker
