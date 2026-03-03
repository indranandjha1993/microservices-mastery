"""
FastAPI E-Commerce Monolith
A well-structured, production-ready monolithic e-commerce application.

Features:
- Clean architecture with separated concerns
- Async/await for high concurrency
- SQLAlchemy ORM with async support
- Pydantic validation
- Structured error handling
- API documentation with Swagger/ReDoc

Run: uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.database import create_tables, drop_tables
from app.schemas import HealthResponse
from app.routes import users, products, orders

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================================================
# Startup / Shutdown Events
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Context manager for application startup and shutdown.
    Creates database tables on startup.
    """
    logger.info("Application startup")
    # Create tables
    await create_tables()
    logger.info("Database tables created")

    yield

    logger.info("Application shutdown")


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="E-Commerce Monolith API",
    description="Production-ready e-commerce monolithic application demonstrating clean architecture patterns",
    version="1.0.0",
    lifespan=lifespan,
)


# ============================================================================
# Middleware
# ============================================================================

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """
    Middleware to log all HTTP requests.
    Useful for debugging and monitoring.
    """
    logger.info(f"{request.method} {request.url.path}")
    response = await call_next(request)
    logger.info(f"Status: {response.status_code}")
    return response


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    """
    Middleware to add request ID for tracing.
    In production, use a proper request ID library.
    """
    request.state.request_id = request.headers.get("X-Request-ID", "local")
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


# ============================================================================
# Exception Handlers
# ============================================================================

@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Handle validation errors."""
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc)},
    )


# ============================================================================
# Routes
# ============================================================================

# Include routers
app.include_router(users.router)
app.include_router(products.router)
app.include_router(orders.router)


# ============================================================================
# Health Checks
# ============================================================================

@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health_check() -> HealthResponse:
    """
    Health check endpoint for monitoring and load balancers.
    """
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow(),
    )


@app.get("/ready", tags=["health"])
async def readiness_check() -> dict:
    """
    Readiness probe for Kubernetes.
    Indicates if the service is ready to accept traffic.
    """
    return {"ready": True}


# ============================================================================
# Root Endpoint
# ============================================================================

@app.get("/", tags=["info"])
async def root() -> dict:
    """
    API root endpoint with basic information.
    """
    return {
        "name": "E-Commerce Monolith API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc",
        "openapi": "/openapi.json",
    }


# ============================================================================
# Error Responses
# ============================================================================

@app.get("/error-example", tags=["testing"])
async def error_example():
    """
    Example endpoint that demonstrates error handling.
    Used for testing error responses.
    """
    raise ValueError("This is an example error")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
