"""API key-based authentication for service-to-service communication."""

import hashlib
import hmac
import logging
import secrets
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, status

logger = logging.getLogger(__name__)


@dataclass
class APIKey:
    """API key credential."""

    key_id: str
    key_secret: str
    service_name: str
    is_active: bool = True
    created_at: datetime = None
    expires_at: Optional[datetime] = None
    permissions: list[str] = None

    def __post_init__(self):
        """Initialize defaults."""
        if self.created_at is None:
            self.created_at = datetime.now(timezone.utc)
        if self.permissions is None:
            self.permissions = []

    def is_expired(self) -> bool:
        """Check if API key is expired."""
        if not self.expires_at:
            return False
        return datetime.now(timezone.utc) >= self.expires_at

    def is_valid(self) -> bool:
        """Check if API key is valid and not expired."""
        return self.is_active and not self.is_expired()


class APIKeyManager:
    """Manages API keys for service-to-service authentication."""

    def __init__(self):
        """Initialize API key manager."""
        self.keys: dict[str, APIKey] = {}
        self.secret_hashes: dict[str, str] = {}

    def generate_api_key(
        self,
        service_name: str,
        expires_in_days: Optional[int] = None,
        permissions: Optional[list[str]] = None,
    ) -> tuple[str, str]:
        """
        Generate new API key pair.

        Args:
            service_name: Name of the service
            expires_in_days: Days until expiration (None = no expiration)
            permissions: List of permissions for this key

        Returns:
            Tuple of (key_id, key_secret) - secret should only be shown once
        """
        key_id = f"sk_{secrets.token_urlsafe(16)}"
        key_secret = secrets.token_urlsafe(32)

        expires_at = None
        if expires_in_days:
            expires_at = datetime.now(timezone.utc) + timedelta(
                days=expires_in_days
            )

        api_key = APIKey(
            key_id=key_id,
            key_secret=key_secret,
            service_name=service_name,
            expires_at=expires_at,
            permissions=permissions or [],
        )

        # Store key with hashed secret
        self.keys[key_id] = api_key
        self.secret_hashes[key_id] = self._hash_secret(key_secret)

        logger.info(f"Generated API key for service: {service_name}")

        return key_id, key_secret

    def verify_api_key(
        self, key_id: str, key_secret: str
    ) -> tuple[bool, Optional[str]]:
        """
        Verify API key pair.

        Args:
            key_id: Key ID
            key_secret: Key secret

        Returns:
            Tuple of (is_valid, error_message)
        """
        if key_id not in self.keys:
            return False, "Invalid API key"

        api_key = self.keys[key_id]

        # Check if key is valid
        if not api_key.is_valid():
            return False, "API key is inactive or expired"

        # Verify secret using constant-time comparison
        stored_hash = self.secret_hashes[key_id]
        provided_hash = self._hash_secret(key_secret)

        if not hmac.compare_digest(stored_hash, provided_hash):
            return False, "Invalid API key secret"

        return True, None

    def revoke_api_key(self, key_id: str) -> bool:
        """
        Revoke an API key.

        Args:
            key_id: Key ID to revoke

        Returns:
            True if revoked, False if not found
        """
        if key_id in self.keys:
            self.keys[key_id].is_active = False
            logger.info(f"Revoked API key: {key_id}")
            return True
        return False

    def rotate_api_key(
        self,
        key_id: str,
        expires_in_days: Optional[int] = None,
    ) -> Optional[tuple[str, str]]:
        """
        Rotate (regenerate) an API key.

        Args:
            key_id: Key ID to rotate
            expires_in_days: Days until new key expires

        Returns:
            Tuple of (new_key_id, new_key_secret) or None if not found
        """
        if key_id not in self.keys:
            return None

        old_key = self.keys[key_id]

        # Revoke old key
        self.revoke_api_key(key_id)

        # Generate new key with same permissions
        new_key_id, new_key_secret = self.generate_api_key(
            service_name=old_key.service_name,
            expires_in_days=expires_in_days,
            permissions=old_key.permissions,
        )

        logger.info(f"Rotated API key from {key_id} to {new_key_id}")

        return new_key_id, new_key_secret

    def list_keys(self, service_name: Optional[str] = None) -> list[dict]:
        """
        List API keys for a service.

        Args:
            service_name: Service to filter by (None = all)

        Returns:
            List of key info dicts (without secrets)
        """
        keys = []
        for key_id, api_key in self.keys.items():
            if service_name and api_key.service_name != service_name:
                continue

            keys.append({
                "key_id": key_id,
                "service_name": api_key.service_name,
                "is_active": api_key.is_active,
                "created_at": api_key.created_at.isoformat(),
                "expires_at": api_key.expires_at.isoformat()
                if api_key.expires_at
                else None,
                "permissions": api_key.permissions,
            })

        return keys

    @staticmethod
    def _hash_secret(secret: str) -> str:
        """Hash API key secret using SHA256."""
        return hashlib.sha256(secret.encode()).hexdigest()


class APIKeyAuthenticator:
    """Authenticator for API key-based requests."""

    def __init__(self, api_key_manager: APIKeyManager):
        """
        Initialize authenticator.

        Args:
            api_key_manager: APIKeyManager instance
        """
        self.manager = api_key_manager

    def extract_api_key(self, request_headers: dict) -> tuple[Optional[str], Optional[str]]:
        """
        Extract API key from request headers.

        Args:
            request_headers: HTTP request headers

        Returns:
            Tuple of (key_id, key_secret) or (None, None) if not found
        """
        auth_header = request_headers.get("Authorization", "")

        if not auth_header.startswith("ApiKey "):
            return None, None

        try:
            key_pair = auth_header[7:].split(":", 1)
            if len(key_pair) != 2:
                return None, None
            return key_pair[0], key_pair[1]
        except Exception:
            return None, None

    def authenticate(
        self, request_headers: dict
    ) -> tuple[bool, Optional[str], Optional[str]]:
        """
        Authenticate request using API key.

        Args:
            request_headers: HTTP request headers

        Returns:
            Tuple of (is_valid, service_name, error_message)
        """
        key_id, key_secret = self.extract_api_key(request_headers)

        if not key_id or not key_secret:
            return False, None, "Missing API key in Authorization header"

        is_valid, error = self.manager.verify_api_key(key_id, key_secret)

        if not is_valid:
            logger.warning(f"Failed API key authentication: {error}")
            return False, None, error

        api_key = self.manager.keys.get(key_id)
        if api_key:
            return True, api_key.service_name, None

        return False, None, "API key not found"

    def create_auth_header(self, key_id: str, key_secret: str) -> str:
        """
        Create Authorization header with API key.

        Args:
            key_id: Key ID
            key_secret: Key secret

        Returns:
            Authorization header value
        """
        return f"ApiKey {key_id}:{key_secret}"


class APIKeyMiddleware:
    """FastAPI middleware for API key authentication."""

    def __init__(
        self,
        api_key_manager: APIKeyManager,
        skip_paths: Optional[list[str]] = None,
    ):
        """
        Initialize middleware.

        Args:
            api_key_manager: APIKeyManager instance
            skip_paths: Paths to skip authentication
        """
        self.authenticator = APIKeyAuthenticator(api_key_manager)
        self.skip_paths = skip_paths or [
            "/health",
            "/docs",
            "/openapi.json",
        ]

    def is_skip_path(self, path: str) -> bool:
        """Check if path should skip authentication."""
        return any(path.startswith(skip) for skip in self.skip_paths)

    async def __call__(self, request, call_next):
        """Process request with API key authentication."""
        # Skip authentication for excluded paths
        if self.is_skip_path(request.url.path):
            return await call_next(request)

        # Authenticate using API key
        is_valid, service_name, error = self.authenticator.authenticate(
            dict(request.headers)
        )

        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=error,
            )

        # Add service info to request state
        request.state.service_name = service_name
        request.state.api_authenticated = True

        return await call_next(request)


# Global manager instance (use DI in production)
global_api_key_manager = APIKeyManager()


# Example usage
EXAMPLE_USAGE = """
# Initialize manager
manager = APIKeyManager()

# Generate API key for a service
key_id, key_secret = manager.generate_api_key(
    service_name="payment-service",
    expires_in_days=365,
    permissions=["read:payments", "write:payments"],
)

# Use in requests
authenticator = APIKeyAuthenticator(manager)
auth_header = authenticator.create_auth_header(key_id, key_secret)

# Send request with auth header
import httpx
response = httpx.get(
    "https://api.example.com/payments",
    headers={"Authorization": auth_header},
)

# Verify API key
is_valid, error = manager.verify_api_key(key_id, key_secret)

# Rotate key
new_key_id, new_key_secret = manager.rotate_api_key(key_id)

# Revoke key
manager.revoke_api_key(key_id)
"""
