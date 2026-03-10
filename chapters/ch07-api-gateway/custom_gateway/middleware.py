"""
Middleware components for the API Gateway

This module provides reusable middleware for:
- Rate limiting with various strategies
- JWT authentication and validation
- Request/response logging and metrics
- Request transformation and validation
- CORS handling
- Security headers
"""

import time
import logging
from typing import Dict, Optional, Callable, Any
from collections import defaultdict, deque
from datetime import datetime, timezone
import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
import jwt
from pydantic import BaseModel

logger = logging.getLogger(__name__)


# ============================================================================
# Rate Limiting Strategies
# ============================================================================

class RateLimiter(BaseHTTPMiddleware):
    """
    Rate limiting middleware with multiple strategies.

    Strategies supported:
    - fixed-window: Simple request count per time window
    - sliding-window: More accurate sliding window counter
    - token-bucket: Token bucket algorithm
    """

    def __init__(
        self,
        app,
        requests_per_minute: int = 100,
        strategy: str = "sliding-window"
    ):
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.strategy = strategy
        self.clients: Dict[str, Any] = defaultdict(lambda: {})

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Rate limit requests based on client IP"""
        client_ip = self._get_client_ip(request)

        if not self._is_allowed(client_ip):
            return Response(
                content='{"error": "Rate limit exceeded"}',
                status_code=429,
                media_type="application/json",
                headers={"Retry-After": "60"}
            )

        response = await call_next(request)

        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(
            self._get_remaining(client_ip)
        )

        return response

    def _is_allowed(self, client_ip: str) -> bool:
        """Check if client is allowed based on strategy"""
        if self.strategy == "fixed-window":
            return self._is_allowed_fixed_window(client_ip)
        elif self.strategy == "sliding-window":
            return self._is_allowed_sliding_window(client_ip)
        elif self.strategy == "token-bucket":
            return self._is_allowed_token_bucket(client_ip)
        return True

    def _is_allowed_fixed_window(self, client_ip: str) -> bool:
        """Fixed window rate limiting"""
        now = time.time()
        window = int(now // 60)  # 1-minute window

        client_data = self.clients[client_ip]

        if client_data.get("window") != window:
            # New window
            client_data["window"] = window
            client_data["count"] = 0

        if client_data["count"] < self.requests_per_minute:
            client_data["count"] += 1
            return True

        return False

    def _is_allowed_sliding_window(self, client_ip: str) -> bool:
        """Sliding window rate limiting (more accurate)"""
        now = time.time()
        window_start = now - 60  # Last 60 seconds

        client_data = self.clients[client_ip]

        # Initialize or get request queue
        if "requests" not in client_data:
            client_data["requests"] = deque()

        requests_queue = client_data["requests"]

        # Remove old requests outside the window
        while requests_queue and requests_queue[0] < window_start:
            requests_queue.popleft()

        # Check if limit exceeded
        if len(requests_queue) < self.requests_per_minute:
            requests_queue.append(now)
            return True

        return False

    def _is_allowed_token_bucket(self, client_ip: str) -> bool:
        """Token bucket rate limiting"""
        now = time.time()
        client_data = self.clients[client_ip]

        # Initialize if needed
        if "tokens" not in client_data:
            client_data["tokens"] = self.requests_per_minute
            client_data["last_update"] = now

        # Refill tokens based on elapsed time
        elapsed = now - client_data["last_update"]
        tokens_to_add = elapsed * (self.requests_per_minute / 60.0)
        client_data["tokens"] = min(
            self.requests_per_minute,
            client_data["tokens"] + tokens_to_add
        )
        client_data["last_update"] = now

        # Check if tokens available
        if client_data["tokens"] >= 1:
            client_data["tokens"] -= 1
            return True

        return False

    def _get_remaining(self, client_ip: str) -> int:
        """Get remaining requests for client"""
        client_data = self.clients[client_ip]
        if self.strategy == "token-bucket":
            return int(client_data.get("tokens", 0))
        else:
            return max(0, self.requests_per_minute - client_data.get("count", 0))

    @staticmethod
    def _get_client_ip(request: Request) -> str:
        """Extract client IP from request"""
        if request.client:
            return request.client.host
        return "unknown"


# ============================================================================
# JWT Authentication
# ============================================================================

class JWTValidator(BaseHTTPMiddleware):
    """JWT validation middleware"""

    def __init__(
        self,
        app,
        secret_key: str = "your-secret-key",
        algorithm: str = "HS256",
        excluded_paths: Optional[list] = None
    ):
        super().__init__(app)
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.excluded_paths = excluded_paths or ["/health", "/auth/token", "/docs", "/openapi.json"]

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Validate JWT token if required"""

        # Skip validation for excluded paths
        if self._is_excluded_path(request.url.path):
            return await call_next(request)

        # Check authorization header
        auth_header = request.headers.get("Authorization")

        if not auth_header:
            return Response(
                content='{"error": "Authorization header missing"}',
                status_code=401,
                media_type="application/json"
            )

        try:
            # Extract and validate token
            token = auth_header.replace("Bearer ", "")
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm]
            )

            # Add user info to request state
            request.state.user = payload

        except jwt.ExpiredSignatureError:
            return Response(
                content='{"error": "Token expired"}',
                status_code=401,
                media_type="application/json"
            )
        except jwt.InvalidTokenError:
            return Response(
                content='{"error": "Invalid token"}',
                status_code=401,
                media_type="application/json"
            )

        return await call_next(request)

    def _is_excluded_path(self, path: str) -> bool:
        """Check if path is excluded from validation"""
        for excluded in self.excluded_paths:
            if path.startswith(excluded):
                return True
        return False


# ============================================================================
# Request/Response Logging
# ============================================================================

class RequestLogger(BaseHTTPMiddleware):
    """Comprehensive request/response logging middleware"""

    def __init__(self, app):
        super().__init__(app)
        self.request_id_header = "X-Request-ID"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Log request and response"""

        # Generate or get request ID
        request_id = request.headers.get(self.request_id_header) or str(uuid.uuid4())
        request.state.request_id = request_id

        # Log request
        self._log_request(request, request_id)

        # Time the request
        start_time = time.time()

        try:
            response = await call_next(request)
        except Exception as e:
            duration = time.time() - start_time
            self._log_error(request, request_id, e, duration)
            raise

        # Calculate response time
        duration = time.time() - start_time

        # Log response
        self._log_response(request, response, request_id, duration)

        # Add request ID to response headers
        response.headers[self.request_id_header] = request_id

        return response

    @staticmethod
    def _log_request(request: Request, request_id: str):
        """Log incoming request"""
        logger.info(
            f"[{request_id}] {request.method} {request.url.path} - "
            f"Client: {request.client.host if request.client else 'unknown'}"
        )

        # Log query parameters if present
        if request.query_params:
            logger.debug(f"[{request_id}] Query params: {dict(request.query_params)}")

        # Log request headers (excluding sensitive ones)
        safe_headers = {
            k: v for k, v in request.headers.items()
            if k.lower() not in ["authorization", "cookie", "x-api-key"]
        }
        logger.debug(f"[{request_id}] Headers: {safe_headers}")

    @staticmethod
    def _log_response(
        request: Request,
        response: Response,
        request_id: str,
        duration: float
    ):
        """Log response"""
        logger.info(
            f"[{request_id}] {response.status_code} - "
            f"Duration: {duration:.3f}s"
        )

        logger.debug(
            f"[{request_id}] Response headers: {dict(response.headers)}"
        )

    @staticmethod
    def _log_error(request: Request, request_id: str, error: Exception, duration: float):
        """Log error"""
        logger.error(
            f"[{request_id}] Error during request handling: {str(error)} - "
            f"Duration: {duration:.3f}s",
            exc_info=True
        )


# ============================================================================
# Security Headers
# ============================================================================

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add security headers"""
        response = await call_next(request)

        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"

        return response


# ============================================================================
# Request Transformation
# ============================================================================

class RequestTransformer(BaseHTTPMiddleware):
    """Transform requests before forwarding"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Transform request"""

        # Add gateway metadata headers
        request.headers.__dict__["X-Gateway"] = "microservices-gateway"
        request.headers.__dict__["X-Timestamp"] = datetime.now(timezone.utc).isoformat()

        if request.client:
            request.headers.__dict__["X-Forwarded-For"] = request.client.host

        return await call_next(request)


# ============================================================================
# Metrics Collection
# ============================================================================

class MetricsCollector(BaseHTTPMiddleware):
    """Collect request/response metrics"""

    def __init__(self, app):
        super().__init__(app)
        self.metrics = {
            "total_requests": 0,
            "total_errors": 0,
            "status_codes": defaultdict(int),
            "response_times": []
        }

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Collect metrics"""

        self.metrics["total_requests"] += 1
        start_time = time.time()

        try:
            response = await call_next(request)
        except Exception as e:
            self.metrics["total_errors"] += 1
            raise

        # Record metrics
        duration = time.time() - start_time
        self.metrics["status_codes"][response.status_code] += 1
        self.metrics["response_times"].append(duration)

        # Keep only last 1000 response times
        if len(self.metrics["response_times"]) > 1000:
            self.metrics["response_times"] = self.metrics["response_times"][-1000:]

        return response

    def get_metrics(self) -> Dict[str, Any]:
        """Get collected metrics"""
        response_times = self.metrics["response_times"]
        avg_time = sum(response_times) / len(response_times) if response_times else 0

        return {
            "total_requests": self.metrics["total_requests"],
            "total_errors": self.metrics["total_errors"],
            "status_codes": dict(self.metrics["status_codes"]),
            "avg_response_time": f"{avg_time:.3f}s",
            "error_rate": (
                f"{(self.metrics['total_errors'] / self.metrics['total_requests'] * 100):.2f}%"
                if self.metrics["total_requests"] > 0 else "0%"
            )
        }


# ============================================================================
# Setup function
# ============================================================================

def setup_middleware(app) -> None:
    """Setup all middleware for the application"""

    # Add security headers
    app.add_middleware(SecurityHeadersMiddleware)

    # Add request/response logging
    app.add_middleware(RequestLogger)

    # Add rate limiting
    app.add_middleware(RateLimiter, requests_per_minute=100, strategy="sliding-window")

    # Add CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-RateLimit-Limit", "X-RateLimit-Remaining"]
    )

    # Add request transformation
    app.add_middleware(RequestTransformer)

    # Add JWT validation (if needed)
    # app.add_middleware(JWTValidator, secret_key="your-secret-key")
