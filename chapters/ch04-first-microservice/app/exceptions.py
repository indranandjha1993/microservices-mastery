"""
Custom Exception Classes
Exceptions that map to HTTP status codes for consistent error handling.
"""

from typing import Optional, Any


class ServiceException(Exception):
    """
    Base exception for all service-level errors.
    Maps to HTTP status codes for REST API responses.
    """

    status_code: int = 500
    message: str = "Internal server error"
    code: str = "INTERNAL_ERROR"

    def __init__(
        self,
        message: Optional[str] = None,
        code: Optional[str] = None,
        status_code: Optional[int] = None,
        details: Optional[dict] = None,
    ):
        """Initialize exception."""
        self.message = message or self.message
        self.code = code or self.code
        self.status_code = status_code or self.status_code
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> dict:
        """Convert exception to dictionary for JSON response."""
        return {
            "code": self.code,
            "message": self.message,
            "status_code": self.status_code,
            "details": self.details,
        }


class ValidationError(ServiceException):
    """Raised when request validation fails."""

    status_code = 400
    code = "VALIDATION_ERROR"
    message = "Validation failed"


class UserNotFound(ServiceException):
    """Raised when user is not found."""

    status_code = 404
    code = "USER_NOT_FOUND"
    message = "User not found"

    def __init__(self, user_id: int):
        """Initialize with user ID."""
        super().__init__(
            message=f"User with ID {user_id} not found",
            details={"user_id": user_id},
        )


class UserAlreadyExists(ServiceException):
    """Raised when trying to create duplicate user."""

    status_code = 409
    code = "USER_ALREADY_EXISTS"
    message = "User already exists"

    def __init__(self, email: str):
        """Initialize with email."""
        super().__init__(
            message=f"User with email {email} already exists",
            details={"email": email},
        )


class InvalidEmail(ServiceException):
    """Raised when email format is invalid."""

    status_code = 400
    code = "INVALID_EMAIL"
    message = "Invalid email format"

    def __init__(self, email: str):
        """Initialize with email."""
        super().__init__(
            message=f"Invalid email format: {email}",
            details={"email": email},
        )


class OperationNotAllowed(ServiceException):
    """Raised when operation is not allowed."""

    status_code = 403
    code = "OPERATION_NOT_ALLOWED"
    message = "Operation not allowed"

    def __init__(self, reason: str):
        """Initialize with reason."""
        super().__init__(message=f"Operation not allowed: {reason}")


class DatabaseError(ServiceException):
    """Raised when database operation fails."""

    status_code = 500
    code = "DATABASE_ERROR"
    message = "Database operation failed"

    def __init__(self, operation: str, details: Optional[str] = None):
        """Initialize with operation details."""
        message = f"Database error during {operation}"
        if details:
            message += f": {details}"
        super().__init__(message=message)


class ExternalServiceError(ServiceException):
    """Raised when external service call fails."""

    status_code = 502
    code = "EXTERNAL_SERVICE_ERROR"
    message = "External service unavailable"

    def __init__(self, service_name: str, status_code: Optional[int] = None):
        """Initialize with service name."""
        message = f"Error calling external service: {service_name}"
        if status_code:
            message += f" (status {status_code})"
        super().__init__(
            message=message,
            details={"service": service_name, "external_status": status_code},
        )


class AuthenticationError(ServiceException):
    """Raised when authentication fails."""

    status_code = 401
    code = "AUTHENTICATION_ERROR"
    message = "Authentication failed"


class AuthorizationError(ServiceException):
    """Raised when authorization fails."""

    status_code = 403
    code = "AUTHORIZATION_ERROR"
    message = "Authorization failed"


class RateLimitExceeded(ServiceException):
    """Raised when rate limit is exceeded."""

    status_code = 429
    code = "RATE_LIMIT_EXCEEDED"
    message = "Rate limit exceeded"

    def __init__(self, reset_after: int):
        """Initialize with reset time."""
        super().__init__(
            message=f"Rate limit exceeded. Retry after {reset_after} seconds",
            details={"reset_after": reset_after},
        )
