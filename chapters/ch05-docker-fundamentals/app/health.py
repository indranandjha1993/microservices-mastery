"""
Health Check Endpoints
Readiness and liveness checks for orchestration platforms.
"""

from typing import Optional
from datetime import datetime
import asyncpg
import aioredis
from fastapi import HTTPException


class HealthChecker:
    """
    Health check implementation.
    Verifies service and dependency health.
    """

    def __init__(
        self,
        database_url: str,
        redis_url: str,
    ):
        """Initialize health checker."""
        self.database_url = database_url
        self.redis_url = redis_url

    async def check_database(self) -> bool:
        """Check database connectivity."""
        try:
            conn = await asyncpg.connect(self.database_url)
            await conn.execute("SELECT 1")
            await conn.close()
            return True
        except Exception as e:
            print(f"Database check failed: {e}")
            return False

    async def check_redis(self) -> bool:
        """Check Redis connectivity."""
        try:
            redis = await aioredis.from_url(self.redis_url)
            pong = await redis.ping()
            await redis.close()
            return pong == b"PONG"
        except Exception as e:
            print(f"Redis check failed: {e}")
            return False

    async def health(self) -> dict:
        """
        Full health check.
        Returns status of all components.
        """
        db_healthy = await self.check_database()
        redis_healthy = await self.check_redis()

        status = "healthy" if (db_healthy and redis_healthy) else "degraded"

        return {
            "status": status,
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {
                "database": "healthy" if db_healthy else "unhealthy",
                "redis": "healthy" if redis_healthy else "unhealthy",
            },
        }

    async def ready(self) -> bool:
        """
        Readiness probe.
        Returns True if ready to accept traffic.
        """
        health = await self.health()
        return health["status"] == "healthy"
