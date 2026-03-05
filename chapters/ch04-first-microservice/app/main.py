"""
User Microservice
Production-ready microservice with proper structure and error handling.
"""

import logging
from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings, validate_settings
from app.database import create_tables, close_engine
from app.schemas import HealthResponse
from app.routes import users
from app.exceptions import ServiceException

# Configure logging
logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# ============================================================================
# Startup / Shutdown
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    logger.info(f"Starting {settings.service_name} v{settings.service_version}")

    # Validate settings on startup
    try:
        validate_settings()
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        raise

    # Create database tables
    await create_tables()
    logger.info("Database initialized")

    yield

    # Cleanup on shutdown
    logger.info(f"Shutting down {settings.service_name}")
    await close_engine()


# ============================================================================
# Application
# ============================================================================

app = FastAPI(
    title=settings.api_title,
    version=settings.service_version,
    docs_url="/docs" if settings.enable_docs else None,
    redoc_url="/redoc" if settings.enable_redoc else None,
    openapi_url="/openapi.json" if settings.enable_docs else None,
    lifespan=lifespan,
)


# ============================================================================
# Middleware
# ============================================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)


# ============================================================================
# Exception Handlers
# ============================================================================

@app.exception_handler(ServiceException)
async def service_exception_handler(request, exc: ServiceException):
    """Handle custom service exceptions."""
    request_id = getattr(request.state, "request_id", "unknown")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.to_dict(),
            "request_id": request_id,
        },
    )


# ============================================================================
# Routes
# ============================================================================

app.include_router(
    users.router,
    prefix=f"{settings.api_prefix}",
)


# ============================================================================
# Health Endpoints
# ============================================================================

@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check() -> HealthResponse:
    """
    Health check endpoint for monitoring and load balancers.
    Always responds with 200 if service is running.
    """
    return HealthResponse(
        status="healthy",
        version=settings.service_version,
        timestamp=datetime.utcnow(),
    )


@app.get("/ready", tags=["health"])
async def readiness_check() -> dict:
    """
    Readiness probe for Kubernetes.
    Indicates if service is ready to accept traffic.
    """
    return {"ready": True}


# ============================================================================
# Root Endpoint
# ============================================================================

@app.get("/", tags=["info"])
async def root() -> dict:
    """API root endpoint with information."""
    return {
        "service": settings.service_name,
        "version": settings.service_version,
        "environment": settings.environment,
        "docs": "/docs" if settings.enable_docs else None,
        "api_prefix": settings.api_prefix,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        workers=settings.workers,
    )
