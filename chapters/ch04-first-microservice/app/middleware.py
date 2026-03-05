"""
Middleware
Cross-cutting concerns: logging, request ID, error handling.
"""

import uuid
import time
import logging
from datetime import datetime
from typing import Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from app.exceptions import ServiceException

logger = logging.getLogger(__name__)


class RequestIDMiddleware:
    """
    Middleware to add request ID for distributed tracing.
    Extracts or generates request ID and adds to response headers.
    """

    def __init__(self, app):
        """Initialize middleware."""
        self.app = app

    async def __call__(self, request: Request, call_next: Callable) -> Response:
        """Process request and add request ID."""
        # Extract or generate request ID
        request_id = request.headers.get(
            "X-Request-ID",
            str(uuid.uuid4()),
        )

        # Store in request state for access in handlers
        request.state.request_id = request_id

        # Process request
        response = await call_next(request)

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id

        return response


class LoggingMiddleware:
    """
    Middleware to log all requests and responses.
    """

    def __init__(self, app):
        """Initialize middleware."""
        self.app = app

    async def __call__(self, request: Request, call_next: Callable) -> Response:
        """Log request and response."""
        # Log request
        request_id = getattr(request.state, "request_id", "unknown")
        logger.info(
            f"Request started",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "client": request.client.host if request.client else "unknown",
            },
        )

        # Time the request
        start_time = time.time()

        try:
            response = await call_next(request)
            duration = time.time() - start_time

            # Log response
            logger.info(
                f"Request completed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": round(duration * 1000, 2),
                },
            )

            return response

        except Exception as exc:
            duration = time.time() - start_time
            logger.error(
                f"Request failed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": round(duration * 1000, 2),
                    "error": str(exc),
                },
            )
            raise


class ExceptionHandlerMiddleware:
    """
    Middleware to catch and format service exceptions.
    """

    def __init__(self, app):
        """Initialize middleware."""
        self.app = app

    async def __call__(self, request: Request, call_next: Callable) -> Response:
        """Handle exceptions."""
        try:
            return await call_next(request)
        except ServiceException as exc:
            request_id = getattr(request.state, "request_id", "unknown")
            logger.warning(
                f"Service exception: {exc.code}",
                extra={
                    "request_id": request_id,
                    "code": exc.code,
                    "message": exc.message,
                },
            )

            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "error": exc.to_dict(),
                    "request_id": request_id,
                },
            )
        except Exception as exc:
            request_id = getattr(request.state, "request_id", "unknown")
            logger.error(
                f"Unexpected error: {str(exc)}",
                extra={
                    "request_id": request_id,
                    "error_type": type(exc).__name__,
                },
                exc_info=True,
            )

            return JSONResponse(
                status_code=500,
                content={
                    "error": {
                        "code": "INTERNAL_ERROR",
                        "message": "Internal server error",
                        "status_code": 500,
                    },
                    "request_id": request_id,
                },
            )
