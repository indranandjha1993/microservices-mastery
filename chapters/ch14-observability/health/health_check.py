"""Comprehensive health check endpoint for microservices."""

import asyncio
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class HealthStatus(str, Enum):
    """Health check status."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class DependencyHealth(BaseModel):
    """Health status of a dependency."""

    name: str = Field(..., description="Dependency name")
    status: HealthStatus = Field(..., description="Health status")
    response_time_ms: Optional[int] = Field(None, description="Response time in ms")
    error: Optional[str] = Field(None, description="Error message if unhealthy")


class HealthCheckResponse(BaseModel):
    """Health check endpoint response."""

    status: HealthStatus = Field(..., description="Overall health status")
    timestamp: datetime = Field(..., description="Health check timestamp")
    version: str = Field(..., description="Service version")
    uptime_seconds: int = Field(..., description="Service uptime in seconds")
    dependencies: list[DependencyHealth] = Field(
        default_factory=list,
        description="Health of external dependencies",
    )
    details: Optional[dict] = Field(None, description="Additional health details")


class HealthChecker:
    """Performs comprehensive health checks."""

    def __init__(self, service_version: str = "1.0.0"):
        """
        Initialize health checker.

        Args:
            service_version: Service version
        """
        self.service_version = service_version
        self.start_time = datetime.now(timezone.utc)
        self.checks = {}

    def register_check(
        self,
        name: str,
        check_fn,
        critical: bool = True,
        timeout_seconds: float = 5.0,
    ) -> None:
        """
        Register a health check.

        Args:
            name: Check name
            check_fn: Async function that returns (is_healthy, response_time_ms, error)
            critical: If True, unhealthy check marks service as unhealthy
            timeout_seconds: Timeout for check function
        """
        self.checks[name] = {
            "fn": check_fn,
            "critical": critical,
            "timeout": timeout_seconds,
        }

    async def check_database(
        self,
        connection_factory,
        query: str = "SELECT 1",
    ) -> tuple[bool, Optional[int], Optional[str]]:
        """
        Check database connectivity.

        Args:
            connection_factory: Factory function to create DB connection
            query: Test query to execute

        Returns:
            Tuple of (is_healthy, response_time_ms, error)
        """
        import time

        try:
            start = time.time()
            async with connection_factory() as conn:
                await conn.execute(query)
            response_time = int((time.time() - start) * 1000)
            return True, response_time, None
        except Exception as e:
            return False, None, str(e)

    async def check_redis(
        self,
        redis_client,
    ) -> tuple[bool, Optional[int], Optional[str]]:
        """
        Check Redis connectivity.

        Args:
            redis_client: Redis client instance

        Returns:
            Tuple of (is_healthy, response_time_ms, error)
        """
        import time

        try:
            start = time.time()
            await redis_client.ping()
            response_time = int((time.time() - start) * 1000)
            return True, response_time, None
        except Exception as e:
            return False, None, str(e)

    async def check_service(
        self,
        service_url: str,
        service_name: str,
    ) -> tuple[bool, Optional[int], Optional[str]]:
        """
        Check external service health.

        Args:
            service_url: Service health check URL
            service_name: Service name for logging

        Returns:
            Tuple of (is_healthy, response_time_ms, error)
        """
        import time

        try:
            import httpx

            start = time.time()
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(service_url)
                response_time = int((time.time() - start) * 1000)

                if response.status_code == 200:
                    return True, response_time, None
                else:
                    return False, response_time, f"HTTP {response.status_code}"
        except Exception as e:
            return False, None, str(e)

    async def run_checks(self) -> HealthCheckResponse:
        """
        Run all registered health checks.

        Returns:
            Health check response
        """
        dependencies = []
        has_critical_error = False

        # Run checks concurrently with timeout
        tasks = []
        check_names = []

        for name, check_config in self.checks.items():
            check_names.append(name)
            task = asyncio.create_task(
                self._run_check_with_timeout(
                    name,
                    check_config,
                )
            )
            tasks.append(task)

        # Wait for all checks
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for name, result in zip(check_names, results):
            if isinstance(result, Exception):
                is_healthy = False
                response_time = None
                error = str(result)
            else:
                is_healthy, response_time, error = result

            dependency = DependencyHealth(
                name=name,
                status=HealthStatus.HEALTHY if is_healthy else HealthStatus.UNHEALTHY,
                response_time_ms=response_time,
                error=error,
            )
            dependencies.append(dependency)

            # Check if critical
            if not is_healthy and self.checks[name].get("critical", False):
                has_critical_error = True

        # Determine overall status
        if has_critical_error:
            overall_status = HealthStatus.UNHEALTHY
        elif any(
            d.status == HealthStatus.UNHEALTHY for d in dependencies
        ):
            overall_status = HealthStatus.DEGRADED
        else:
            overall_status = HealthStatus.HEALTHY

        # Calculate uptime
        uptime = (
            datetime.now(timezone.utc) - self.start_time
        ).total_seconds()

        return HealthCheckResponse(
            status=overall_status,
            timestamp=datetime.now(timezone.utc),
            version=self.service_version,
            uptime_seconds=int(uptime),
            dependencies=dependencies,
        )

    async def _run_check_with_timeout(
        self,
        name: str,
        check_config: dict,
    ) -> tuple[bool, Optional[int], Optional[str]]:
        """
        Run check with timeout.

        Args:
            name: Check name
            check_config: Check configuration

        Returns:
            Check result
        """
        try:
            result = await asyncio.wait_for(
                check_config["fn"](),
                timeout=check_config["timeout"],
            )
            return result
        except asyncio.TimeoutError:
            return False, None, f"Health check timeout after {check_config['timeout']}s"
        except Exception as e:
            return False, None, str(e)


# FastAPI integration
async def create_health_endpoint(health_checker: HealthChecker):
    """
    Create FastAPI health check endpoint handler.

    Args:
        health_checker: HealthChecker instance

    Returns:
        Async endpoint function
    """

    async def health_check():
        """Health check endpoint."""
        return await health_checker.run_checks()

    return health_check


def setup_health_checks(app, health_checker: HealthChecker) -> None:
    """
    Setup health check endpoint in FastAPI app.

    Args:
        app: FastAPI application
        health_checker: HealthChecker instance
    """

    @app.get("/health", response_model=HealthCheckResponse)
    async def health():
        """Health check endpoint."""
        return await health_checker.run_checks()

    @app.get("/health/ready", response_model=HealthCheckResponse)
    async def readiness():
        """Readiness probe endpoint."""
        return await health_checker.run_checks()

    @app.get("/health/live")
    async def liveness():
        """Liveness probe endpoint."""
        return {
            "status": "alive",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


# Example usage
HEALTH_CHECK_EXAMPLE = """
from fastapi import FastAPI
from health_check import HealthChecker, setup_health_checks

app = FastAPI()
health_checker = HealthChecker(service_version="1.0.0")

# Register database check
async def check_db():
    # Return (is_healthy, response_time_ms, error)
    return True, 50, None

health_checker.register_check("database", check_db, critical=True)

# Register external service check
async def check_payment_service():
    is_healthy, response_time, error = await health_checker.check_service(
        "http://payment-service:8000/health",
        "payment-service",
    )
    return is_healthy, response_time, error

health_checker.register_check("payment_service", check_payment_service, critical=False)

# Setup health endpoints
setup_health_checks(app, health_checker)

# Access at:
# GET /health - Full health check
# GET /health/ready - Readiness probe
# GET /health/live - Liveness probe
"""
