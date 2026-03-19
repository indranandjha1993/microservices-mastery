"""Structured JSON logging with correlation IDs for microservices."""

import json
import logging
import logging.handlers
import os
import sys
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any, Optional

# Context variable to store correlation ID
correlation_id_var: ContextVar[str] = ContextVar(
    "correlation_id", default=None
)


class CorrelationIDFilter(logging.Filter):
    """Add correlation ID to log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Add correlation ID to record."""
        correlation_id = correlation_id_var.get()
        if not correlation_id:
            correlation_id = str(uuid.uuid4())
            correlation_id_var.set(correlation_id)

        record.correlation_id = correlation_id
        return True


class JSONFormatter(logging.Formatter):
    """Format log records as JSON."""

    def __init__(
        self,
        service_name: str,
        environment: str = "development",
        version: str = "1.0.0",
    ):
        """
        Initialize JSON formatter.

        Args:
            service_name: Name of the service
            environment: Environment (development, staging, production)
            version: Service version
        """
        super().__init__()
        self.service_name = service_name
        self.environment = environment
        self.version = version

    def format(self, record: logging.LogRecord) -> str:
        """
        Format log record as JSON.

        Args:
            record: Log record

        Returns:
            JSON formatted log string
        """
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": self.service_name,
            "environment": self.environment,
            "version": self.version,
            "correlation_id": getattr(record, "correlation_id", None),
            "trace_id": getattr(record, "trace_id", None),
            "span_id": getattr(record, "span_id", None),
        }

        # Add request context if available
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id
        if hasattr(record, "user_id"):
            log_data["user_id"] = record.user_id
        if hasattr(record, "user_roles"):
            log_data["user_roles"] = record.user_roles

        # Add timing information
        if hasattr(record, "duration_ms"):
            log_data["duration_ms"] = record.duration_ms
        if hasattr(record, "status_code"):
            log_data["status_code"] = record.status_code

        # Add exception information
        if record.exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": self.formatException(record.exc_info),
            }

        # Add extra fields
        if hasattr(record, "extra_fields"):
            log_data.update(record.extra_fields)

        # Remove None values
        log_data = {k: v for k, v in log_data.items() if v is not None}

        return json.dumps(log_data, default=str)


class StructuredLogger:
    """Wrapper around standard logger with structured logging support."""

    def __init__(self, name: str, level: int = logging.INFO):
        """
        Initialize structured logger.

        Args:
            name: Logger name
            level: Logging level
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)

    def set_context(
        self,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        user_roles: Optional[list[str]] = None,
    ) -> None:
        """
        Set logging context for all subsequent logs.

        Args:
            correlation_id: Correlation ID for request tracing
            user_id: User ID from auth context
            user_roles: User roles
        """
        if correlation_id:
            correlation_id_var.set(correlation_id)

        # Store in thread-local context (for log filters)
        context = {
            "user_id": user_id,
            "user_roles": user_roles,
        }
        self.logger.user_context = context

    def debug(
        self,
        message: str,
        **kwargs: Any,
    ) -> None:
        """Log debug message."""
        self._log(logging.DEBUG, message, **kwargs)

    def info(
        self,
        message: str,
        **kwargs: Any,
    ) -> None:
        """Log info message."""
        self._log(logging.INFO, message, **kwargs)

    def warning(
        self,
        message: str,
        **kwargs: Any,
    ) -> None:
        """Log warning message."""
        self._log(logging.WARNING, message, **kwargs)

    def error(
        self,
        message: str,
        exc_info: bool = False,
        **kwargs: Any,
    ) -> None:
        """Log error message."""
        self._log(
            logging.ERROR, message, exc_info=exc_info, **kwargs
        )

    def critical(
        self,
        message: str,
        **kwargs: Any,
    ) -> None:
        """Log critical message."""
        self._log(logging.CRITICAL, message, **kwargs)

    def _log(
        self,
        level: int,
        message: str,
        exc_info: bool = False,
        **kwargs: Any,
    ) -> None:
        """
        Internal logging method.

        Args:
            level: Logging level
            message: Log message
            exc_info: Include exception info
            **kwargs: Additional fields to include in log
        """
        record = self.logger.makeRecord(
            self.logger.name,
            level,
            "(unknown file)",
            0,
            message,
            (),
            None,
        )

        # Add exception info if requested
        if exc_info:
            record.exc_info = sys.exc_info()

        # Add extra fields
        if kwargs:
            record.extra_fields = kwargs

        # Add user context
        if hasattr(self.logger, "user_context"):
            for key, value in self.logger.user_context.items():
                if value:
                    setattr(record, key, value)

        self.logger.handle(record)


def get_correlation_id() -> str:
    """
    Get current correlation ID.

    Returns:
        Current correlation ID or new one if not set
    """
    correlation_id = correlation_id_var.get()
    if not correlation_id:
        correlation_id = str(uuid.uuid4())
        correlation_id_var.set(correlation_id)
    return correlation_id


def set_correlation_id(correlation_id: str) -> None:
    """
    Set correlation ID for current request.

    Args:
        correlation_id: Correlation ID value
    """
    correlation_id_var.set(correlation_id)


class LogConfig:
    """Log configuration helper."""

    @staticmethod
    def configure_json_logging(
        service_name: str,
        environment: str = "development",
        version: str = "1.0.0",
        level: int = logging.INFO,
    ) -> logging.Logger:
        """
        Configure JSON logging for the application.

        Args:
            service_name: Name of the service
            environment: Environment name
            version: Service version
            level: Logging level

        Returns:
            Configured logger
        """
        # Create root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(level)

        # Remove existing handlers
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)

        # Create console handler with JSON formatter
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)

        # Add correlation ID filter
        correlation_filter = CorrelationIDFilter()
        console_handler.addFilter(correlation_filter)

        # Add JSON formatter
        json_formatter = JSONFormatter(
            service_name=service_name,
            environment=environment,
            version=version,
        )
        console_handler.setFormatter(json_formatter)

        root_logger.addHandler(console_handler)

        return root_logger

    @staticmethod
    def configure_file_logging(
        log_file: str,
        service_name: str,
        environment: str = "development",
        max_bytes: int = 10485760,  # 10MB
        backup_count: int = 5,
    ) -> None:
        """
        Configure file logging with rotation.

        Args:
            log_file: Path to log file
            service_name: Service name
            environment: Environment name
            max_bytes: Max file size before rotation
            backup_count: Number of backup files to keep
        """
        root_logger = logging.getLogger()

        # Create rotating file handler
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
        )
        file_handler.setLevel(logging.INFO)

        # Add correlation ID filter
        correlation_filter = CorrelationIDFilter()
        file_handler.addFilter(correlation_filter)

        # Add JSON formatter
        json_formatter = JSONFormatter(
            service_name=service_name,
            environment=environment,
        )
        file_handler.setFormatter(json_formatter)

        root_logger.addHandler(file_handler)
