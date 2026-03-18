"""JWT token generation, verification, and refresh logic."""

import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional, Tuple

from jose import JWTError, jwt
from pydantic import BaseModel, Field

from .models import User, UserRole


class JWTConfig(BaseModel):
    """JWT configuration."""

    secret_key: str = Field(
        default_factory=lambda: os.getenv("JWT_SECRET_KEY", "dev-secret-key-change-in-production")
    )
    algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=15)
    refresh_token_expire_days: int = Field(default=7)


class TokenClaims(BaseModel):
    """Claims to be included in JWT token."""

    sub: str = Field(..., description="Subject (user ID)")
    exp: datetime = Field(..., description="Expiration time")
    iat: datetime = Field(..., description="Issued at time")
    roles: list[str] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=list)
    jti: str = Field(default_factory=lambda: str(uuid.uuid4()))


class JWTHandler:
    """Handles JWT token creation, verification, and refresh operations."""

    def __init__(self, config: Optional[JWTConfig] = None):
        """Initialize JWT handler with configuration."""
        self.config = config or JWTConfig()
        self._refresh_token_blacklist: set[str] = set()

    def create_access_token(self, user: User, expires_delta: Optional[timedelta] = None) -> str:
        """
        Create a JWT access token for a user.

        Args:
            user: User object
            expires_delta: Custom expiration delta (uses config default if None)

        Returns:
            Encoded JWT token string
        """
        now = datetime.now(timezone.utc)
        expires_delta = expires_delta or timedelta(
            minutes=self.config.access_token_expire_minutes
        )
        expires = now + expires_delta

        claims = {
            "sub": user.user_id,
            "exp": expires,
            "iat": now,
            "roles": [role.value if isinstance(role, UserRole) else role for role in user.roles],
            "jti": str(uuid.uuid4()),
        }

        return jwt.encode(
            claims, self.config.secret_key, algorithm=self.config.algorithm
        )

    def create_refresh_token(self, user_id: str) -> str:
        """
        Create a refresh token for token rotation.

        Args:
            user_id: User identifier

        Returns:
            Encoded refresh token
        """
        now = datetime.now(timezone.utc)
        expires = now + timedelta(days=self.config.refresh_token_expire_days)

        claims = {
            "sub": user_id,
            "type": "refresh",
            "exp": expires,
            "iat": now,
            "jti": str(uuid.uuid4()),
        }

        return jwt.encode(
            claims, self.config.secret_key, algorithm=self.config.algorithm
        )

    def create_token_pair(self, user: User) -> Dict[str, str]:
        """
        Create both access and refresh tokens.

        Args:
            user: User object

        Returns:
            Dictionary with access_token and refresh_token
        """
        access_token = self.create_access_token(user)
        refresh_token = self.create_refresh_token(user.user_id)

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": self.config.access_token_expire_minutes * 60,
        }

    def verify_token(self, token: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
        """
        Verify a JWT token.

        Args:
            token: JWT token string

        Returns:
            Tuple of (is_valid, decoded_payload, error_message)
        """
        try:
            payload = jwt.decode(
                token, self.config.secret_key, algorithms=[self.config.algorithm]
            )
            return True, payload, None
        except JWTError as e:
            return False, None, str(e)

    def verify_access_token(self, token: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
        """
        Verify an access token (must not be refresh token).

        Args:
            token: JWT token string

        Returns:
            Tuple of (is_valid, decoded_payload, error_message)
        """
        is_valid, payload, error = self.verify_token(token)

        if not is_valid:
            return False, None, error

        if payload.get("type") == "refresh":
            return False, None, "Invalid token type: expected access token"

        return True, payload, None

    def verify_refresh_token(self, token: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
        """
        Verify a refresh token.

        Args:
            token: Refresh token string

        Returns:
            Tuple of (is_valid, decoded_payload, error_message)
        """
        is_valid, payload, error = self.verify_token(token)

        if not is_valid:
            return False, None, error

        if payload.get("type") != "refresh":
            return False, None, "Invalid token type: expected refresh token"

        # Check if token is blacklisted (revoked)
        jti = payload.get("jti")
        if jti in self._refresh_token_blacklist:
            return False, None, "Token has been revoked"

        return True, payload, None

    def refresh_access_token(
        self, refresh_token: str, user: User
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Refresh an access token using a valid refresh token.

        Args:
            refresh_token: Valid refresh token
            user: User object

        Returns:
            Tuple of (is_valid, new_access_token, error_message)
        """
        is_valid, payload, error = self.verify_refresh_token(refresh_token)

        if not is_valid:
            return False, None, error

        # Verify the refresh token belongs to the user
        if payload.get("sub") != user.user_id:
            return False, None, "Token does not belong to this user"

        # Create new access token
        new_access_token = self.create_access_token(user)

        return True, new_access_token, None

    def revoke_refresh_token(self, refresh_token: str) -> bool:
        """
        Revoke (blacklist) a refresh token.

        Args:
            refresh_token: Token to revoke

        Returns:
            Success status
        """
        is_valid, payload, _ = self.verify_token(refresh_token)

        if is_valid:
            jti = payload.get("jti")
            if jti:
                self._refresh_token_blacklist.add(jti)
                return True

        return False

    def decode_token(self, token: str) -> Optional[Dict]:
        """
        Decode a token without verification (for debugging only).

        Args:
            token: JWT token string

        Returns:
            Decoded payload or None if invalid
        """
        try:
            payload = jwt.decode(
                token, self.config.secret_key, algorithms=[self.config.algorithm],
                options={"verify_signature": False}
            )
            return payload
        except JWTError:
            return None

    def get_token_expiry(self, token: str) -> Optional[datetime]:
        """
        Get token expiration time.

        Args:
            token: JWT token string

        Returns:
            Expiration datetime or None if invalid
        """
        payload = self.decode_token(token)
        if payload and "exp" in payload:
            return datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        return None

    def is_token_expired(self, token: str) -> bool:
        """
        Check if token is expired.

        Args:
            token: JWT token string

        Returns:
            True if expired, False otherwise
        """
        expiry = self.get_token_expiry(token)
        if not expiry:
            return True
        return datetime.now(timezone.utc) >= expiry
