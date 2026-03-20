"""Combined resilient HTTP client using all resilience patterns."""

import asyncio
import logging
from typing import Any, Optional

import httpx

from ..circuit_breaker.circuit_breaker import CircuitBreaker, CircuitBreakerException
from ..retry.retry_decorator import Retry, RetryConfig, RetryException
from ..timeout.timeout_handler import TimeoutException
from ..fallback.fallback_handler import CachedFallback

logger = logging.getLogger(__name__)


class ResilientHttpClient:
    """HTTP client with all resilience patterns combined."""

    def __init__(
        self,
        base_url: str = "",
        circuit_breaker_threshold: int = 5,
        circuit_breaker_timeout: int = 60,
        max_retries: int = 3,
        timeout_seconds: float = 30.0,
        cache_ttl_seconds: int = 3600,
        enable_cache: bool = True,
    ):
        """
        Initialize resilient HTTP client.

        Args:
            base_url: Base URL for requests
            circuit_breaker_threshold: Circuit breaker failure threshold
            circuit_breaker_timeout: Circuit breaker recovery timeout
            max_retries: Maximum retry attempts
            timeout_seconds: Request timeout
            cache_ttl_seconds: Cache time-to-live
            enable_cache: Enable caching fallback
        """
        self.base_url = base_url
        self.timeout_seconds = timeout_seconds
        self.enable_cache = enable_cache

        # Circuit breaker
        self.circuit_breaker = CircuitBreaker(
            name="http_client",
            failure_threshold=circuit_breaker_threshold,
            recovery_timeout_seconds=circuit_breaker_timeout,
        )

        # Retry configuration
        self.retry_config = RetryConfig(
            max_attempts=max_retries,
            initial_delay_seconds=1.0,
            max_delay_seconds=30.0,
        )

        # Cache fallback
        self.cache = {} if enable_cache else None
        self.cache_ttl = cache_ttl_seconds

        # HTTP client
        self.client = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout_seconds,
        )

    async def get(
        self,
        url: str,
        fallback_value: Optional[Any] = None,
        use_cache: bool = True,
        **kwargs,
    ) -> Any:
        """
        Make GET request with resilience.

        Args:
            url: URL to request
            fallback_value: Fallback value on failure
            use_cache: Use cache fallback
            **kwargs: Additional request kwargs

        Returns:
            Response JSON or fallback value
        """
        return await self._request(
            "GET",
            url,
            fallback_value=fallback_value,
            use_cache=use_cache,
            **kwargs,
        )

    async def post(
        self,
        url: str,
        fallback_value: Optional[Any] = None,
        use_cache: bool = False,
        **kwargs,
    ) -> Any:
        """
        Make POST request with resilience.

        Args:
            url: URL to request
            fallback_value: Fallback value on failure
            use_cache: Use cache fallback
            **kwargs: Additional request kwargs

        Returns:
            Response JSON or fallback value
        """
        return await self._request(
            "POST",
            url,
            fallback_value=fallback_value,
            use_cache=use_cache,
            **kwargs,
        )

    async def _request(
        self,
        method: str,
        url: str,
        fallback_value: Optional[Any] = None,
        use_cache: bool = True,
        **kwargs,
    ) -> Any:
        """
        Make HTTP request with all resilience patterns.

        Args:
            method: HTTP method
            url: URL to request
            fallback_value: Fallback value
            use_cache: Use caching
            **kwargs: Request kwargs

        Returns:
            Response or fallback
        """
        # Check circuit breaker
        if self.circuit_breaker.state.value == "open":
            logger.warning("Circuit breaker is open, using fallback")
            if fallback_value is not None:
                return fallback_value
            raise CircuitBreakerException(
                "Circuit breaker is open and no fallback available"
            )

        # Check cache first if enabled
        cache_key = f"{method}:{url}"
        if use_cache and self.enable_cache and cache_key in self.cache:
            cached_data = self.cache[cache_key]
            logger.debug(f"Cache hit for {cache_key}")
            return cached_data["value"]

        # Retry with exponential backoff
        retry = Retry(self.retry_config)

        async def make_request():
            try:
                async with asyncio.timeout(self.timeout_seconds):
                    response = await self.client.request(
                        method,
                        url,
                        **kwargs,
                    )
                    response.raise_for_status()
                    data = response.json()

                    # Cache successful response
                    if use_cache and self.enable_cache:
                        self.cache[cache_key] = {
                            "value": data,
                            "timestamp": asyncio.get_event_loop().time(),
                        }

                    return data
            except httpx.HTTPError as e:
                logger.error(f"HTTP error for {method} {url}: {e}")
                raise

        try:
            # Try with retry and circuit breaker
            result = await retry.call_async(make_request)
            self.circuit_breaker._on_success()
            return result

        except RetryException as e:
            logger.error(f"Request failed after retries: {e}")
            self.circuit_breaker._on_failure()

            if fallback_value is not None:
                logger.info("Using provided fallback value")
                return fallback_value

            raise

        except (TimeoutException, asyncio.TimeoutError) as e:
            logger.error(f"Request timeout: {e}")
            self.circuit_breaker._on_failure()

            if fallback_value is not None:
                return fallback_value

            raise

        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            self.circuit_breaker._on_failure()

            if fallback_value is not None:
                return fallback_value

            raise

    async def close(self) -> None:
        """Close HTTP client."""
        await self.client.aclose()

    async def __aenter__(self):
        """Context manager enter."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        await self.close()

    def get_circuit_breaker_status(self) -> dict:
        """Get circuit breaker status."""
        return self.circuit_breaker.get_metrics()

    def clear_cache(self) -> None:
        """Clear cache."""
        if self.cache:
            self.cache.clear()
            logger.info("Cache cleared")


# Example usage
RESILIENT_CLIENT_EXAMPLE = """
import asyncio
from resilient_client import ResilientHttpClient

async def main():
    async with ResilientHttpClient(
        base_url="https://api.example.com",
        circuit_breaker_threshold=5,
        max_retries=3,
        timeout_seconds=10.0,
    ) as client:
        try:
            # With fallback
            data = await client.get(
                "/users/123",
                fallback_value={"id": 123, "name": "Unknown"},
            )
            print(f"User data: {data}")

            # Check circuit breaker status
            status = client.get_circuit_breaker_status()
            print(f"Circuit breaker: {status}")

        except Exception as e:
            print(f"Request failed: {e}")

asyncio.run(main())
"""
