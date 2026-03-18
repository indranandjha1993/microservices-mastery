"""JWT verification middleware for API gateway."""

import logging
from typing import Callable, Optional

from fastapi import HTTPException, Request, status
from jose import JWTError, jwt

logger = logging.getLogger(__name__)


class JWTAuthMiddleware:
    """Middleware for JWT token verification at gateway level."""

    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        skip_paths: Optional[list[str]] = None,
    ):
        """
        Initialize JWT auth middleware.

        Args:
            secret_key: Secret key for JWT verification
            algorithm: JWT algorithm to use
            skip_paths: Paths that don't require authentication
        """
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.skip_paths = skip_paths or [
            "/health",
            "/metrics",
            "/auth/login",
            "/auth/refresh",
            "/docs",
            "/openapi.json",
        ]

    def is_skip_path(self, path: str) -> bool:
        """Check if path should skip authentication."""
        for skip_path in self.skip_paths:
            if path.startswith(skip_path):
                return True
        return False

    def extract_token(self, authorization: Optional[str]) -> Optional[str]:
        """
        Extract JWT token from Authorization header.

        Args:
            authorization: Authorization header value

        Returns:
            JWT token or None if not found
        """
        if not authorization:
            return None

        parts = authorization.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return None

        return parts[1]

    def verify_token(self, token: str) -> dict:
        """
        Verify JWT token and return decoded payload.

        Args:
            token: JWT token

        Returns:
            Decoded token payload

        Raises:
            JWTError: If token is invalid
        """
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
            )
            return payload
        except JWTError as e:
            logger.warning(f"JWT verification failed: {str(e)}")
            raise

    async def __call__(
        self, request: Request, call_next: Callable
    ) -> "Response":  # type: ignore
        """
        Process request and verify JWT token.

        Args:
            request: HTTP request
            call_next: Next middleware/handler

        Returns:
            Response from next handler
        """
        # Skip authentication for excluded paths
        if self.is_skip_path(request.url.path):
            return await call_next(request)

        # Extract token from Authorization header
        authorization = request.headers.get("Authorization")
        token = self.extract_token(authorization)

        if not token:
            logger.warning(f"Missing token for path: {request.url.path}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing or invalid authorization header",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Verify token
        try:
            payload = self.verify_token(token)
        except JWTError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Add user information to request state
        request.state.user_id = payload.get("sub")
        request.state.user_roles = payload.get("roles", [])
        request.state.user_permissions = payload.get("permissions", [])
        request.state.token_jti = payload.get("jti")

        # Add custom header with user info for downstream services
        request.headers.__dict__["x-user-id"] = payload.get("sub")
        request.headers.__dict__["x-user-roles"] = ",".join(
            payload.get("roles", [])
        )

        logger.debug(
            f"Token verified for user: {payload.get('sub')}, roles: {payload.get('roles')}"
        )

        return await call_next(request)


class AuthContextMiddleware:
    """Middleware that extracts auth context without strict verification."""

    async def __call__(
        self, request: Request, call_next: Callable
    ) -> "Response":  # type: ignore
        """
        Extract auth context from request without strict verification.

        Args:
            request: HTTP request
            call_next: Next middleware/handler

        Returns:
            Response from next handler
        """
        # Initialize default context
        request.state.user_id = None
        request.state.user_roles = []
        request.state.user_permissions = []
        request.state.is_authenticated = False

        # Try to extract token and context
        authorization = request.headers.get("Authorization")
        if authorization and authorization.startswith("Bearer "):
            token = authorization[7:]
            try:
                # Note: In production, use proper JWT verification
                request.state.token = token
                request.state.is_authenticated = True
            except Exception as e:
                logger.debug(f"Failed to extract auth context: {str(e)}")

        return await call_next(request)


class RateLimitMiddleware:
    """Rate limiting middleware for auth endpoints."""

    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        """
        Initialize rate limiting middleware.

        Args:
            max_requests: Max requests per window
            window_seconds: Time window in seconds
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.request_history: dict[str, list] = {}

    async def __call__(
        self, request: Request, call_next: Callable
    ) -> "Response":  # type: ignore
        """
        Check rate limits for request.

        Args:
            request: HTTP request
            call_next: Next middleware/handler

        Returns:
            Response or rate limit error
        """
        from datetime import datetime, timedelta, timezone

        # Get client identifier
        client_id = request.client.host if request.client else "unknown"

        # Initialize history for client
        if client_id not in self.request_history:
            self.request_history[client_id] = []

        # Clean old requests outside window
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(seconds=self.window_seconds)
        self.request_history[client_id] = [
            ts for ts in self.request_history[client_id] if ts > cutoff
        ]

        # Check rate limit
        if len(self.request_history[client_id]) >= self.max_requests:
            logger.warning(
                f"Rate limit exceeded for client: {client_id}"
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
            )

        # Record request
        self.request_history[client_id].append(now)

        return await call_next(request)


def create_auth_middleware_chain(
    secret_key: str,
    algorithm: str = "HS256",
    skip_paths: Optional[list[str]] = None,
    enable_rate_limit: bool = True,
) -> list[tuple[type, dict]]:
    """
    Create a chain of authentication middleware.

    Args:
        secret_key: JWT secret key
        algorithm: JWT algorithm
        skip_paths: Paths to skip authentication
        enable_rate_limit: Enable rate limiting

    Returns:
        List of (middleware_class, config) tuples for FastAPI
    """
    middleware_chain = [
        (AuthContextMiddleware, {}),
        (
            JWTAuthMiddleware,
            {
                "secret_key": secret_key,
                "algorithm": algorithm,
                "skip_paths": skip_paths,
            },
        ),
    ]

    if enable_rate_limit:
        middleware_chain.append(
            (RateLimitMiddleware, {"max_requests": 100, "window_seconds": 60})
        )

    return middleware_chain
