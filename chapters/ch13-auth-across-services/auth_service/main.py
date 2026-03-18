"""Authentication service with JWT and RBAC support."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, status
from passlib.context import CryptContext
from pydantic import BaseModel

from .jwt_handler import JWTConfig, JWTHandler
from .models import User, UserCreate, UserInDB, UserLogin, UserRole
from .rbac import InsufficientPermissionError, InsufficientRoleError, Permission, PermissionChecker


# Security configuration
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
jwt_handler = JWTHandler()

# In-memory user storage (replace with database in production)
users_db: dict[str, UserInDB] = {}
refresh_token_store: dict[str, dict] = {}


# Response schemas
class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    user_id: str
    username: str
    email: str
    roles: list[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


# Dependency to extract current user from token
async def get_current_user(authorization: Optional[str] = None) -> dict:
    """
    Extract and verify user from JWT token in Authorization header.

    Args:
        authorization: Authorization header value

    Returns:
        Decoded user information

    Raises:
        HTTPException: If token is invalid or missing
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authorization header",
        )

    token = authorization[7:]  # Remove "Bearer " prefix

    is_valid, payload, error = jwt_handler.verify_access_token(token)

    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {error}",
        )

    return {
        "user_id": payload.get("sub"),
        "roles": payload.get("roles", []),
        "jti": payload.get("jti"),
    }


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_user_or_404(username_or_email: str) -> Optional[UserInDB]:
    """Get user by username or email."""
    for user in users_db.values():
        if user.username == username_or_email or user.email == username_or_email:
            return user
    return None


# FastAPI application
app = FastAPI(
    title="Authentication Service",
    description="Microservice authentication with JWT and RBAC",
    version="1.0.0",
)


@app.post("/auth/login", response_model=LoginResponse)
async def login(credentials: UserLogin) -> LoginResponse:
    """
    Authenticate user and return access and refresh tokens.

    Args:
        credentials: Username/email and password

    Returns:
        LoginResponse with tokens

    Raises:
        HTTPException: If credentials are invalid
    """
    user = get_user_or_404(credentials.username)

    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    # Update last login
    user.last_login = datetime.now(timezone.utc)

    # Create tokens
    tokens = jwt_handler.create_token_pair(User(**user.model_dump(exclude={"password_hash"})))

    # Store refresh token
    refresh_token_store[tokens["refresh_token"]] = {
        "user_id": user.user_id,
        "created_at": datetime.now(timezone.utc),
    }

    return LoginResponse(
        access_token=tokens["access_token"],
        refresh_token=tokens["refresh_token"],
        expires_in=tokens["expires_in"],
    )


@app.post("/auth/refresh", response_model=RefreshResponse)
async def refresh_access_token(request: dict) -> RefreshResponse:
    """
    Refresh an expired access token using a valid refresh token.

    Args:
        request: Request containing refresh_token

    Returns:
        RefreshResponse with new access token

    Raises:
        HTTPException: If refresh token is invalid
    """
    refresh_token = request.get("refresh_token")

    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing refresh_token",
        )

    is_valid, payload, error = jwt_handler.verify_refresh_token(refresh_token)

    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid refresh token: {error}",
        )

    user_id = payload.get("sub")
    user = users_db.get(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Create new access token
    new_access_token = jwt_handler.create_access_token(
        User(**user.model_dump(exclude={"password_hash"}))
    )

    return RefreshResponse(
        access_token=new_access_token,
        expires_in=jwt_handler.config.access_token_expire_minutes * 60,
    )


@app.post("/auth/logout")
async def logout(
    current_user: dict = Depends(get_current_user),
    request: dict = None,
) -> dict:
    """
    Logout user by revoking refresh token.

    Args:
        current_user: Current authenticated user
        request: Request containing refresh_token to revoke

    Returns:
        Success response
    """
    if request:
        refresh_token = request.get("refresh_token")
        if refresh_token:
            jwt_handler.revoke_refresh_token(refresh_token)
            refresh_token_store.pop(refresh_token, None)

    return {"message": "Successfully logged out"}


@app.post("/auth/verify")
async def verify_token(request: dict) -> dict:
    """
    Verify and decode a JWT token.

    Args:
        request: Request containing token to verify

    Returns:
        Token verification result with decoded payload
    """
    token = request.get("token")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing token",
        )

    is_valid, payload, error = jwt_handler.verify_token(token)

    return {
        "valid": is_valid,
        "expired": jwt_handler.is_token_expired(token),
        "payload": payload,
        "error": error,
    }


@app.post("/users", response_model=UserResponse)
async def create_user(
    user_data: UserCreate,
    current_user: dict = Depends(get_current_user),
) -> UserResponse:
    """
    Create a new user (admin only).

    Args:
        user_data: User creation data
        current_user: Current authenticated user (must be admin)

    Returns:
        Created user data

    Raises:
        HTTPException: If user is not admin or user already exists
    """
    # Check admin permission
    try:
        checker = PermissionChecker(current_user.get("roles", []))
        checker.require_permission(Permission.WRITE_USERS)
    except InsufficientPermissionError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e),
        )

    # Check if user already exists
    if get_user_or_404(user_data.username) or get_user_or_404(user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already exists",
        )

    # Create user
    user_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    new_user = UserInDB(
        user_id=user_id,
        username=user_data.username,
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        roles=user_data.roles,
        is_active=True,
        created_at=now,
        updated_at=now,
    )

    users_db[user_id] = new_user

    return UserResponse(**new_user.model_dump(exclude={"password_hash"}))


@app.get("/users/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: dict = Depends(get_current_user),
) -> UserResponse:
    """
    Get current authenticated user information.

    Args:
        current_user: Current authenticated user

    Returns:
        Current user data
    """
    user = users_db.get(current_user["user_id"])

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return UserResponse(**user.model_dump(exclude={"password_hash"}))


@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "healthy", "service": "auth-service"}


@app.get("/")
async def root() -> dict:
    """Root endpoint."""
    return {
        "service": "Authentication Service",
        "version": "1.0.0",
        "endpoints": [
            "POST /auth/login",
            "POST /auth/refresh",
            "POST /auth/logout",
            "POST /auth/verify",
            "POST /users",
            "GET /users/me",
            "GET /health",
        ],
    }


# Initialize with test user
def init_test_user():
    """Initialize with a test user for development."""
    test_user = UserInDB(
        user_id="test-user-1",
        username="testuser",
        email="test@example.com",
        password_hash=hash_password("password123"),
        roles=[UserRole.USER],
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    users_db["test-user-1"] = test_user

    admin_user = UserInDB(
        user_id="admin-user-1",
        username="admin",
        email="admin@example.com",
        password_hash=hash_password("admin123"),
        roles=[UserRole.ADMIN],
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    users_db["admin-user-1"] = admin_user


init_test_user()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
