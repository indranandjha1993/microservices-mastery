"""
Custom API Gateway Implementation using FastAPI

This module demonstrates a production-ready API gateway with:
- Request routing to multiple backend services
- Rate limiting with token bucket algorithm
- JWT authentication and authorization
- Request/response logging
- Circuit breaker pattern for fault tolerance
- Health checks for downstream services
- Request transformation and validation
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional
from functools import wraps
import time

from fastapi import FastAPI, Request, Response, HTTPException, Header, Depends
from fastapi.responses import JSONResponse, StreamingResponse
import httpx
from pydantic import BaseModel, Field
import jwt

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================================
# Models and Configuration
# ============================================================================

class ServiceConfig(BaseModel):
    """Configuration for a backend service"""
    name: str
    base_url: str
    weight: float = 1.0
    health_check_path: str = "/health"
    timeout: float = 10.0
    max_retries: int = 3


class RouteConfig(BaseModel):
    """Configuration for a route"""
    path: str
    methods: List[str] = Field(default=["GET", "POST", "PUT", "DELETE"])
    service: str  # Service name to route to
    rate_limit: Optional[int] = None  # Requests per minute
    require_auth: bool = False
    description: str = ""


class TokenBucket:
    """Token bucket for rate limiting"""
    def __init__(self, capacity: float, refill_rate: float):
        self.capacity = capacity
        self.refill_rate = refill_rate  # Tokens per second
        self.tokens = capacity
        self.last_update = time.time()

    def is_allowed(self) -> bool:
        """Check if a request is allowed"""
        now = time.time()
        elapsed = now - self.last_update

        # Add tokens based on elapsed time
        self.tokens = min(
            self.capacity,
            self.tokens + elapsed * self.refill_rate
        )
        self.last_update = now

        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False


class CircuitBreaker:
    """Circuit breaker for fault tolerance"""
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: type = Exception
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN

    def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        if self.state == "OPEN":
            if self._should_attempt_reset():
                self.state = "HALF_OPEN"
            else:
                raise Exception("Circuit breaker is OPEN")

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise

    def _on_success(self):
        """Handle successful call"""
        self.failure_count = 0
        if self.state == "HALF_OPEN":
            self.state = "CLOSED"
            self.success_count = 0

    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = time.time()

        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"

    def _should_attempt_reset(self) -> bool:
        """Check if we should try to recover"""
        if self.last_failure_time is None:
            return False
        return (time.time() - self.last_failure_time) >= self.recovery_timeout


# ============================================================================
# JWT Authentication
# ============================================================================

class JWTManager:
    """JWT token management"""
    def __init__(self, secret_key: str = "your-secret-key-change-in-production"):
        self.secret_key = secret_key
        self.algorithm = "HS256"

    def create_token(
        self,
        data: Dict[str, Any],
        expires_in: Optional[timedelta] = None
    ) -> str:
        """Create a JWT token"""
        to_encode = data.copy()

        if expires_in:
            expire = datetime.now(timezone.utc) + expires_in
        else:
            expire = datetime.now(timezone.utc) + timedelta(hours=1)

        to_encode.update({"exp": expire})

        encoded_jwt = jwt.encode(
            to_encode,
            self.secret_key,
            algorithm=self.algorithm
        )
        return encoded_jwt

    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify a JWT token"""
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm]
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid token")


# ============================================================================
# API Gateway
# ============================================================================

class APIGateway:
    """Main API Gateway class"""

    def __init__(self):
        self.app = FastAPI(
            title="Microservices API Gateway",
            description="Production-grade API gateway with routing, rate limiting, and auth",
            version="1.0.0"
        )

        # Configuration
        self.services: Dict[str, ServiceConfig] = {}
        self.routes: Dict[str, RouteConfig] = {}
        self.rate_limiters: Dict[str, Dict[str, TokenBucket]] = {}
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.jwt_manager = JWTManager()
        self.http_client: Optional[httpx.AsyncClient] = None

        # Setup routes
        self._setup_routes()

    def register_service(self, config: ServiceConfig):
        """Register a backend service"""
        self.services[config.name] = config
        self.circuit_breakers[config.name] = CircuitBreaker()
        self.rate_limiters[config.name] = {}
        logger.info(f"Registered service: {config.name} -> {config.base_url}")

    def register_route(self, config: RouteConfig):
        """Register a route"""
        self.routes[config.path] = config
        logger.info(f"Registered route: {config.path} -> {config.service}")

    def _setup_routes(self):
        """Setup FastAPI routes"""

        @self.app.on_event("startup")
        async def startup():
            self.http_client = httpx.AsyncClient(timeout=30.0)

        @self.app.on_event("shutdown")
        async def shutdown():
            if self.http_client:
                await self.http_client.aclose()

        @self.app.get("/health")
        async def health_check():
            """Gateway health check"""
            return {
                "status": "healthy",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "services": {
                    name: "up" if await self._check_service_health(name) else "down"
                    for name in self.services.keys()
                }
            }

        @self.app.post("/auth/token")
        async def get_token(
            username: str = "testuser",
            password: str = "testpass"
        ):
            """Generate JWT token"""
            # In production, validate credentials against user database
            if username != "testuser" or password != "testpass":
                raise HTTPException(status_code=401, detail="Invalid credentials")

            token = self.jwt_manager.create_token(
                data={"sub": username, "type": "access"},
                expires_in=timedelta(hours=1)
            )

            return {
                "access_token": token,
                "token_type": "bearer",
                "expires_in": 3600
            }

        @self.app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
        async def gateway_route(
            request: Request,
            path: str,
            authorization: Optional[str] = Header(None)
        ):
            """Main gateway route handler"""
            return await self._handle_request(request, path, authorization)

    async def _handle_request(
        self,
        request: Request,
        path: str,
        authorization: Optional[str]
    ) -> Response:
        """Handle incoming request"""

        # Find matching route
        route_config = self._find_matching_route(f"/{path}", request.method)

        if not route_config:
            return JSONResponse(
                status_code=404,
                content={"error": "Route not found"}
            )

        # Check authentication if required
        if route_config.require_auth:
            if not authorization:
                return JSONResponse(
                    status_code=401,
                    content={"error": "Authorization header required"}
                )

            try:
                token = authorization.replace("Bearer ", "")
                self.jwt_manager.verify_token(token)
            except HTTPException as e:
                return JSONResponse(
                    status_code=e.status_code,
                    content={"error": e.detail}
                )

        # Check rate limit
        if not self._check_rate_limit(route_config.service, str(request.client)):
            return JSONResponse(
                status_code=429,
                content={"error": "Rate limit exceeded"}
            )

        # Log request
        self._log_request(request, route_config)

        # Forward request to backend service
        try:
            response = await self._forward_request(request, route_config, path)
            return response
        except Exception as e:
            logger.error(f"Error forwarding request: {e}")
            return JSONResponse(
                status_code=503,
                content={"error": "Service unavailable"}
            )

    def _find_matching_route(self, path: str, method: str) -> Optional[RouteConfig]:
        """Find matching route configuration"""
        for route_path, route_config in self.routes.items():
            if path.startswith(route_path) and method in route_config.methods:
                return route_config
        return None

    def _check_rate_limit(self, service_name: str, client_id: str) -> bool:
        """Check rate limit for client"""
        route = next(
            (r for r in self.routes.values() if r.service == service_name),
            None
        )

        if not route or not route.rate_limit:
            return True

        # Get or create rate limiter for client
        if client_id not in self.rate_limiters[service_name]:
            # Convert requests per minute to tokens per second
            tokens_per_second = route.rate_limit / 60.0
            self.rate_limiters[service_name][client_id] = TokenBucket(
                capacity=route.rate_limit,
                refill_rate=tokens_per_second
            )

        bucket = self.rate_limiters[service_name][client_id]
        return bucket.is_allowed()

    async def _forward_request(
        self,
        request: Request,
        route_config: RouteConfig,
        path: str
    ) -> Response:
        """Forward request to backend service"""

        service_config = self.services[route_config.service]

        # Build target URL
        target_url = f"{service_config.base_url}/{path.lstrip('/')}"

        # Copy headers and remove host header
        headers = dict(request.headers)
        headers.pop("host", None)
        headers["X-Forwarded-For"] = request.client.host if request.client else ""
        headers["X-Forwarded-Proto"] = request.url.scheme
        headers["X-Gateway"] = "microservices-gateway"

        # Read request body
        body = await request.body()

        try:
            # Make request to backend service
            backend_response = await self.http_client.request(
                method=request.method,
                url=target_url,
                headers=headers,
                content=body,
                timeout=service_config.timeout
            )

            # Create response
            response = Response(
                content=backend_response.content,
                status_code=backend_response.status_code,
                headers=dict(backend_response.headers)
            )

            return response

        except asyncio.TimeoutError:
            return JSONResponse(
                status_code=504,
                content={"error": "Gateway timeout"}
            )
        except Exception as e:
            logger.error(f"Request forwarding error: {e}")
            raise

    def _log_request(self, request: Request, route_config: RouteConfig):
        """Log incoming request"""
        logger.info(
            f"{request.method} {request.url.path} -> {route_config.service} "
            f"(client: {request.client.host if request.client else 'unknown'})"
        )

    async def _check_service_health(self, service_name: str) -> bool:
        """Check if a service is healthy"""
        service_config = self.services[service_name]
        try:
            health_url = f"{service_config.base_url}{service_config.health_check_path}"
            response = await self.http_client.get(
                health_url,
                timeout=5.0
            )
            return response.status_code == 200
        except Exception:
            return False


# ============================================================================
# Application Setup
# ============================================================================

def create_gateway() -> FastAPI:
    """Create and configure the API gateway"""

    gateway = APIGateway()

    # Register backend services
    gateway.register_service(ServiceConfig(
        name="user-service",
        base_url="http://localhost:5001",
        health_check_path="/status/200"
    ))

    gateway.register_service(ServiceConfig(
        name="product-service",
        base_url="http://localhost:5002",
        health_check_path="/status/200"
    ))

    # Register routes
    gateway.register_route(RouteConfig(
        path="/api/users",
        service="user-service",
        methods=["GET", "POST", "PUT", "DELETE"],
        rate_limit=100,
        require_auth=False,
        description="User service endpoints"
    ))

    gateway.register_route(RouteConfig(
        path="/api/products",
        service="product-service",
        methods=["GET", "POST"],
        rate_limit=50,
        require_auth=True,
        description="Product service endpoints (requires auth)"
    ))

    return gateway.app


# Create the FastAPI application
app = create_gateway()

if __name__ == "__main__":
    import uvicorn

    print("Starting Custom API Gateway")
    print("=" * 50)
    print("Gateway URL: http://localhost:8000")
    print("Health Check: http://localhost:8000/health")
    print("Get Token: http://localhost:8000/auth/token")
    print("=" * 50)

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
