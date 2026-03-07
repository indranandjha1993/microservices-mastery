"""
Docker Example Application
FastAPI service with PostgreSQL and Redis integration.
Demonstrates Docker and Docker Compose usage.
"""

import os
from datetime import datetime
from fastapi import FastAPI
from app.health import HealthChecker

# Configuration from environment
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://ecommerce_user:ecommerce_password@postgres:5432/ecommerce_db",
)
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Create FastAPI app
app = FastAPI(
    title="Microservices Example",
    description="Example service with Docker and Docker Compose",
    version="1.0.0",
    debug=DEBUG,
)

# Initialize health checker
health_checker = HealthChecker(
    database_url=DATABASE_URL,
    redis_url=REDIS_URL,
)


# ============================================================================
# Health Endpoints
# ============================================================================

@app.get("/health")
async def health():
    """
    Health check endpoint.
    Used by load balancers and monitoring systems.
    """
    return await health_checker.health()


@app.get("/ready")
async def ready():
    """
    Readiness probe.
    Indicates if service is ready to accept traffic.
    """
    if await health_checker.ready():
        return {"ready": True}
    else:
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="Service not ready")


# ============================================================================
# Info Endpoints
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint with service information."""
    return {
        "service": "Microservices Example",
        "version": "1.0.0",
        "environment": "docker",
        "timestamp": datetime.utcnow().isoformat(),
        "debug": DEBUG,
    }


@app.get("/config")
async def config():
    """Display configuration (non-sensitive)."""
    return {
        "debug": DEBUG,
        "log_level": LOG_LEVEL,
        "has_database": "postgres" in DATABASE_URL,
        "has_redis": "redis" in REDIS_URL,
    }


@app.get("/services/status")
async def services_status():
    """Check status of dependent services."""
    health = await health_checker.health()
    return health


# ============================================================================
# Example Endpoints
# ============================================================================

@app.get("/api/items")
async def list_items():
    """Example endpoint."""
    return {
        "items": [
            {"id": 1, "name": "Item 1"},
            {"id": 2, "name": "Item 2"},
            {"id": 3, "name": "Item 3"},
        ]
    }


@app.get("/api/items/{item_id}")
async def get_item(item_id: int):
    """Example endpoint with path parameter."""
    return {
        "id": item_id,
        "name": f"Item {item_id}",
        "description": f"This is item number {item_id}",
    }


@app.post("/api/items")
async def create_item(item: dict):
    """Example endpoint with request body."""
    return {
        "id": 4,
        "name": item.get("name", "New Item"),
        "created_at": datetime.utcnow().isoformat(),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=DEBUG,
    )
