"""Shared token and authentication schemas for microservices."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class TokenPayload(BaseModel):
    """JWT token payload structure."""

    sub: str = Field(..., description="Subject (user ID)")
    exp: datetime = Field(..., description="Expiration time")
    iat: datetime = Field(..., description="Issued at")
    roles: List[str] = Field(default_factory=list, description="User roles")
    permissions: List[str] = Field(
        default_factory=list, description="Specific permissions"
    )
    scope: str = Field("", description="OAuth-style scope string")


class TokenResponse(BaseModel):
    """Token response from auth service."""

    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="Refresh token for token rotation")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Token expiration time in seconds")


class TokenRefreshRequest(BaseModel):
    """Request to refresh an access token."""

    refresh_token: str = Field(..., description="Valid refresh token")


class TokenVerifyRequest(BaseModel):
    """Request to verify a token."""

    token: str = Field(..., description="Token to verify")


class TokenVerifyResponse(BaseModel):
    """Response from token verification."""

    valid: bool = Field(..., description="Whether token is valid")
    expired: bool = Field(default=False, description="Whether token is expired")
    payload: Optional[TokenPayload] = Field(
        default=None, description="Decoded payload if valid"
    )
    error: Optional[str] = Field(None, description="Error message if invalid")


class ServiceCredentials(BaseModel):
    """Service-to-service authentication credentials."""

    service_id: str = Field(..., description="Unique service identifier")
    api_key: str = Field(..., description="API key for authentication")
    roles: List[str] = Field(default_factory=list, description="Service roles")


class ServiceToken(BaseModel):
    """Token for service-to-service authentication."""

    service_id: str = Field(..., description="Service identifier")
    token: str = Field(..., description="Signed token")
    created_at: datetime = Field(..., description="Token creation time")
    expires_at: datetime = Field(..., description="Token expiration time")


class UserInfo(BaseModel):
    """Decoded user information from token."""

    user_id: str = Field(..., description="User ID")
    username: Optional[str] = Field(None, description="Username")
    email: Optional[str] = Field(None, description="Email address")
    roles: List[str] = Field(default_factory=list, description="User roles")
    permissions: List[str] = Field(
        default_factory=list, description="User permissions"
    )
    scopes: List[str] = Field(default_factory=list, description="OAuth scopes")
