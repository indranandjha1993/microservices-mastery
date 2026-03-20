"""Tests for circuit breaker pattern."""

import asyncio
import pytest

from circuit_breaker.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerException,
    CircuitState,
)


class TestCircuitBreaker:
    """Test circuit breaker implementation."""

    def test_initial_state_closed(self):
        """Test circuit starts in closed state."""
        breaker = CircuitBreaker("test")
        assert breaker.state == CircuitState.CLOSED

    def test_successful_calls(self):
        """Test successful calls don't open circuit."""

        def success_fn():
            return "success"

        breaker = CircuitBreaker("test", failure_threshold=3)

        for i in range(5):
            result = breaker.call(success_fn)
            assert result == "success"
            assert breaker.state == CircuitState.CLOSED

    def test_open_circuit_on_failures(self):
        """Test circuit opens after threshold failures."""

        def fail_fn():
            raise Exception("failure")

        breaker = CircuitBreaker("test", failure_threshold=3)

        for i in range(3):
            with pytest.raises(Exception):
                breaker.call(fail_fn)

        assert breaker.state == CircuitState.OPEN

    def test_circuit_open_rejects_requests(self):
        """Test open circuit rejects new requests."""

        breaker = CircuitBreaker("test")
        breaker.state = CircuitState.OPEN
        breaker.last_failure_time = None

        with pytest.raises(CircuitBreakerException):
            breaker.call(lambda: "success")

    def test_half_open_on_recovery_timeout(self):
        """Test circuit transitions to half-open after timeout."""
        from datetime import datetime, timedelta, timezone

        breaker = CircuitBreaker("test", recovery_timeout_seconds=1)

        # Force open
        breaker.state = CircuitState.OPEN
        breaker.last_failure_time = (
            datetime.now(timezone.utc) - timedelta(seconds=2)
        )

        # Should transition to half-open
        def success_fn():
            return "success"

        result = breaker.call(success_fn)
        assert result == "success"
        assert breaker.state == CircuitState.HALF_OPEN

    def test_close_from_half_open(self):
        """Test circuit closes from half-open after successes."""

        def success_fn():
            return "success"

        breaker = CircuitBreaker("test", success_threshold=2)
        breaker.state = CircuitState.HALF_OPEN

        breaker.call(success_fn)
        assert breaker.state == CircuitState.HALF_OPEN

        breaker.call(success_fn)
        assert breaker.state == CircuitState.CLOSED

    def test_reopen_from_half_open(self):
        """Test circuit reopens from half-open on failure."""

        def fail_fn():
            raise Exception("failure")

        breaker = CircuitBreaker("test")
        breaker.state = CircuitState.HALF_OPEN

        with pytest.raises(Exception):
            breaker.call(fail_fn)

        assert breaker.state == CircuitState.OPEN

    @pytest.mark.asyncio
    async def test_async_calls(self):
        """Test async function support."""

        async def async_success():
            return "success"

        breaker = CircuitBreaker("test")
        result = await breaker.call_async(async_success)
        assert result == "success"

    def test_metrics(self):
        """Test metrics collection."""
        breaker = CircuitBreaker("test")
        metrics = breaker.get_metrics()

        assert metrics["name"] == "test"
        assert metrics["state"] == "closed"
        assert metrics["failure_count"] == 0
        assert metrics["failure_threshold"] == 5

    def test_reset(self):
        """Test circuit breaker reset."""

        def fail_fn():
            raise Exception("failure")

        breaker = CircuitBreaker("test", failure_threshold=2)

        for i in range(2):
            with pytest.raises(Exception):
                breaker.call(fail_fn)

        assert breaker.state == CircuitState.OPEN

        breaker.reset()
        assert breaker.state == CircuitState.CLOSED
        assert breaker.failure_count == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
