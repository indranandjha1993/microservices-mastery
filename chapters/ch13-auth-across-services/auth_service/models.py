"""Domain models for authentication service."""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, validator


class UserRole(str, Enum):
    """Available user roles."""

    ADMIN = "admin"
    USER = "user"
    SERVICE = "service"
    VIEWER = "viewer"


class Permission(str, Enum):
    """Available permissions."""

    READ_USERS = "read:users"
    WRITE_USERS = "write:users"
    DELETE_USERS = "delete:users"
    READ_DATA = "read:data"
    WRITE_DATA = "write:data"
    ADMIN_ACCESS = "admin:access"


class UserCreate(BaseModel):
    """Schema for creating a new user."""

    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8)
    roles: List[UserRole] = Field(default=[UserRole.USER])

    @validator("username")
    def username_alphanumeric(cls, v: str) -> str:
        """Validate username contains only alphanumeric characters and underscores."""
        if not v.replace("_", "").isalnum():
            raise ValueError("Username must be alphanumeric with optional underscores")
        return v


class UserLogin(BaseModel):
    """Schema for user login."""

    username: str = Field(..., description="Username or email")
    password: str = Field(..., description="Password")


class User(BaseModel):
    """User domain model."""

    user_id: str = Field(..., description="Unique user identifier")
    username: str = Field(..., description="Username")
    email: str = Field(..., description="Email address")
    roles: List[UserRole] = Field(default=[UserRole.USER])
    is_active: bool = Field(default=True)
    created_at: datetime = Field(...)
    updated_at: datetime = Field(...)
    last_login: Optional[datetime] = Field(None)

    class Config:
        use_enum_values = True


class UserInDB(User):
    """User model as stored in database (includes hashed password)."""

    password_hash: str = Field(..., description="Bcrypt password hash")


class RefreshTokenPayload(BaseModel):
    """Payload for refresh token storage."""

    refresh_token_id: str = Field(..., description="Unique refresh token ID")
    user_id: str = Field(..., description="User ID")
    issued_at: datetime = Field(...)
    expires_at: datetime = Field(...)
    is_revoked: bool = Field(default=False)


class ServiceAccount(BaseModel):
    """Service account for service-to-service authentication."""

    service_id: str = Field(..., description="Unique service identifier")
    service_name: str = Field(..., description="Human-readable service name")
    api_key: str = Field(..., description="API key for authentication")
    api_key_hash: str = Field(..., description="Hashed API key")
    roles: List[UserRole] = Field(default=[UserRole.SERVICE])
    permissions: List[Permission] = Field(default_factory=list)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(...)
    last_used: Optional[datetime] = Field(None)


class AuditLog(BaseModel):
    """Audit log for authentication events."""

    audit_id: str = Field(..., description="Unique audit log ID")
    event_type: str = Field(
        ..., description="Type of event (login, logout, token_refresh, etc.)"
    )
    user_id: Optional[str] = Field(None, description="User ID if applicable")
    service_id: Optional[str] = Field(None, description="Service ID if applicable")
    status: str = Field(..., description="Status (success, failure)")
    ip_address: Optional[str] = Field(None, description="IP address of requester")
    user_agent: Optional[str] = Field(None, description="User agent string")
    details: Optional[dict] = Field(None, description="Additional event details")
    timestamp: datetime = Field(...)

    class Config:
        use_enum_values = True
