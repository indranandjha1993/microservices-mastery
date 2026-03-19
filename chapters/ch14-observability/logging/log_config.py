"""Logging configuration for microservices."""

import logging
import logging.config
import os
from typing import Any, Dict


def get_log_config(
    service_name: str,
    environment: str = "development",
    log_level: str = "INFO",
) -> Dict[str, Any]:
    """
    Get logging configuration dictionary.

    Args:
        service_name: Name of the service
        environment: Environment name
        log_level: Default log level

    Returns:
        Python logging configuration dict
    """
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "json": {
                "()": "logging.Formatter",
                "format": '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s", "service": "'
                + service_name
                + '"}',
            },
            "standard": {
                "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "level": log_level,
                "formatter": "standard",
                "stream": "ext://sys.stdout",
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "level": log_level,
                "formatter": "json",
                "filename": f"/var/log/{service_name}.log",
                "maxBytes": 10485760,
                "backupCount": 5,
            },
        },
        "root": {
            "level": log_level,
            "handlers": ["console"],
        },
    }


def setup_logging(
    service_name: str,
    environment: str = "development",
    log_level: str = None,
    log_file: bool = False,
) -> None:
    """
    Setup logging for the application.

    Args:
        service_name: Name of the service
        environment: Environment name
        log_level: Log level (uses LOG_LEVEL env var if not provided)
        log_file: Whether to enable file logging
    """
    if log_level is None:
        log_level = os.getenv("LOG_LEVEL", "INFO")

    config = get_log_config(service_name, environment, log_level)

    if not log_file:
        # Remove file handler
        config["root"]["handlers"] = ["console"]

    logging.config.dictConfig(config)


class RequestLoggingMiddleware:
    """Middleware for logging HTTP requests with correlation IDs."""

    def __init__(
        self,
        app,
        logger: logging.Logger = None,
        skip_paths: list[str] = None,
    ):
        """
        Initialize middleware.

        Args:
            app: ASGI application
            logger: Logger instance
            skip_paths: Paths to skip logging
        """
        self.app = app
        self.logger = logger or logging.getLogger(__name__)
        self.skip_paths = skip_paths or ["/health", "/metrics"]

    async def __call__(self, scope, receive, send):
        """Process request and log."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        import time
        from logging import LogRecord

        path = scope.get("path", "")
        method = scope.get("method", "")

        # Skip logging for certain paths
        if any(path.startswith(skip) for skip in self.skip_paths):
            await self.app(scope, receive, send)
            return

        # Extract correlation ID from headers
        headers = dict(scope.get("headers", []))
        correlation_id = headers.get(b"x-correlation-id", b"").decode()

        # Start timing
        start_time = time.time()
        status_code = 200

        async def send_wrapper(message):
            """Wrap send to capture status code."""
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        # Log request
        self.logger.info(
            f"{method} {path}",
            extra={
                "correlation_id": correlation_id,
                "method": method,
                "path": path,
            },
        )

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            # Log response
            duration_ms = (time.time() - start_time) * 1000
            self.logger.info(
                f"{method} {path} completed",
                extra={
                    "correlation_id": correlation_id,
                    "status_code": status_code,
                    "duration_ms": int(duration_ms),
                },
            )


class ContextVarMiddleware:
    """Middleware for managing request context variables."""

    def __init__(self, app):
        """Initialize middleware."""
        self.app = app

    async def __call__(self, scope, receive, send):
        """Process request with context."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        import uuid
        from contextvars import ContextVar

        # Create context variables
        request_id_var = ContextVar("request_id", default=None)
        user_id_var = ContextVar("user_id", default=None)

        # Extract or generate request ID
        headers = dict(scope.get("headers", []))
        request_id = (
            headers.get(b"x-request-id", b"").decode()
            or str(uuid.uuid4())
        )
        request_id_var.set(request_id)

        # Extract user ID from headers
        user_id = headers.get(b"x-user-id", b"").decode()
        if user_id:
            user_id_var.set(user_id)

        # Store in scope for downstream access
        scope["request_id"] = request_id
        scope["user_id"] = user_id

        await self.app(scope, receive, send)


def get_logger(
    name: str,
    level: int = logging.INFO,
) -> logging.Logger:
    """
    Get or create a logger instance.

    Args:
        name: Logger name
        level: Logger level

    Returns:
        Logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    return logger
