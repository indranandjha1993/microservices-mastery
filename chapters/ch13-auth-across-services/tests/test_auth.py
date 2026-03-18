"""Tests for authentication and authorization functionality."""

import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from auth_service.jwt_handler import JWTConfig, JWTHandler
from auth_service.main import app, users_db
from auth_service.models import User, UserRole
from auth_service.rbac import (
    InsufficientPermissionError,
    InsufficientRoleError,
    Permission,
    PermissionChecker,
    RoleHierarchy,
)
from service_to_service.api_key_auth import APIKeyManager


# Fixtures
@pytest.fixture
def client():
    """FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def jwt_handler():
    """JWT handler instance."""
    return JWTHandler()


@pytest.fixture
def api_key_manager():
    """API key manager instance."""
    return APIKeyManager()


# JWT Handler Tests
class TestJWTHandler:
    """Test JWT token creation and verification."""

    def test_create_access_token(self, jwt_handler):
        """Test creating access token."""
        user = User(
            user_id="test-user-1",
            username="testuser",
            email="test@example.com",
            roles=[UserRole.USER],
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        token = jwt_handler.create_access_token(user)
        assert token is not None
        assert len(token) > 0

    def test_create_refresh_token(self, jwt_handler):
        """Test creating refresh token."""
        token = jwt_handler.create_refresh_token("test-user-1")
        assert token is not None
        assert len(token) > 0

    def test_verify_valid_token(self, jwt_handler):
        """Test verifying valid token."""
        user = User(
            user_id="test-user-1",
            username="testuser",
            email="test@example.com",
            roles=[UserRole.USER],
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        token = jwt_handler.create_access_token(user)
        is_valid, payload, error = jwt_handler.verify_token(token)

        assert is_valid is True
        assert error is None
        assert payload["sub"] == "test-user-1"
        assert UserRole.USER.value in payload["roles"]

    def test_verify_invalid_token(self, jwt_handler):
        """Test verifying invalid token."""
        is_valid, payload, error = jwt_handler.verify_token("invalid.token.here")

        assert is_valid is False
        assert payload is None
        assert error is not None

    def test_token_expiration(self, jwt_handler):
        """Test token expiration."""
        user = User(
            user_id="test-user-1",
            username="testuser",
            email="test@example.com",
            roles=[UserRole.USER],
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        # Create token that expires immediately
        token = jwt_handler.create_access_token(user, expires_delta=timedelta(seconds=-1))
        is_expired = jwt_handler.is_token_expired(token)

        assert is_expired is True

    def test_refresh_token_rotation(self, jwt_handler):
        """Test refresh token rotation."""
        user = User(
            user_id="test-user-1",
            username="testuser",
            email="test@example.com",
            roles=[UserRole.USER],
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        refresh_token = jwt_handler.create_refresh_token(user.user_id)
        is_valid, new_token, error = jwt_handler.refresh_access_token(
            refresh_token, user
        )

        assert is_valid is True
        assert error is None
        assert new_token is not None
        assert new_token != ""

    def test_revoke_refresh_token(self, jwt_handler):
        """Test revoking refresh token."""
        refresh_token = jwt_handler.create_refresh_token("test-user-1")

        # Verify token works
        is_valid, _, _ = jwt_handler.verify_refresh_token(refresh_token)
        assert is_valid is True

        # Revoke token
        jwt_handler.revoke_refresh_token(refresh_token)

        # Verify token no longer works
        is_valid, _, error = jwt_handler.verify_refresh_token(refresh_token)
        assert is_valid is False
        assert "revoked" in error.lower()


# RBAC Tests
class TestRoleHierarchy:
    """Test role hierarchy and permission mapping."""

    def test_get_admin_permissions(self):
        """Test admin role has all permissions."""
        permissions = RoleHierarchy.get_all_permissions([UserRole.ADMIN])

        assert Permission.READ_USERS in permissions
        assert Permission.WRITE_USERS in permissions
        assert Permission.DELETE_USERS in permissions
        assert Permission.ADMIN_ACCESS in permissions

    def test_get_user_permissions(self):
        """Test user role has limited permissions."""
        permissions = RoleHierarchy.get_all_permissions([UserRole.USER])

        assert Permission.READ_DATA in permissions
        assert Permission.WRITE_DATA in permissions
        assert Permission.ADMIN_ACCESS not in permissions

    def test_has_role(self):
        """Test role checking."""
        assert RoleHierarchy.has_role([UserRole.ADMIN], UserRole.ADMIN) is True
        assert RoleHierarchy.has_role([UserRole.USER], UserRole.ADMIN) is False

    def test_has_permission(self):
        """Test permission checking."""
        assert (
            RoleHierarchy.has_permission([UserRole.ADMIN], Permission.ADMIN_ACCESS)
            is True
        )
        assert (
            RoleHierarchy.has_permission([UserRole.USER], Permission.ADMIN_ACCESS)
            is False
        )

    def test_has_any_role(self):
        """Test any role checking."""
        roles = {UserRole.ADMIN, UserRole.USER}
        assert (
            RoleHierarchy.has_any_role([UserRole.USER], roles) is True
        )
        assert (
            RoleHierarchy.has_any_role([UserRole.VIEWER], roles) is False
        )

    def test_has_all_roles(self):
        """Test all roles checking."""
        roles = {UserRole.ADMIN}
        assert (
            RoleHierarchy.has_all_roles([UserRole.ADMIN], roles) is True
        )
        assert (
            RoleHierarchy.has_all_roles([UserRole.USER], roles) is False
        )


class TestPermissionChecker:
    """Test permission checking utility."""

    def test_require_permission_success(self):
        """Test successful permission check."""
        checker = PermissionChecker([UserRole.ADMIN])
        checker.require_permission(Permission.ADMIN_ACCESS)

    def test_require_permission_failure(self):
        """Test permission check failure."""
        checker = PermissionChecker([UserRole.USER])

        with pytest.raises(InsufficientPermissionError):
            checker.require_permission(Permission.ADMIN_ACCESS)

    def test_require_role_success(self):
        """Test successful role check."""
        checker = PermissionChecker([UserRole.ADMIN])
        checker.require_role(UserRole.ADMIN)

    def test_require_role_failure(self):
        """Test role check failure."""
        checker = PermissionChecker([UserRole.USER])

        with pytest.raises(InsufficientRoleError):
            checker.require_role(UserRole.ADMIN)

    def test_can_perform(self):
        """Test can_perform method."""
        admin_checker = PermissionChecker([UserRole.ADMIN])
        user_checker = PermissionChecker([UserRole.USER])

        assert admin_checker.can_perform(Permission.ADMIN_ACCESS) is True
        assert user_checker.can_perform(Permission.ADMIN_ACCESS) is False


# API Key Tests
class TestAPIKeyManager:
    """Test API key management."""

    def test_generate_api_key(self, api_key_manager):
        """Test generating API key."""
        key_id, key_secret = api_key_manager.generate_api_key(
            service_name="payment-service"
        )

        assert key_id.startswith("sk_")
        assert len(key_secret) > 0

    def test_verify_api_key(self, api_key_manager):
        """Test verifying API key."""
        key_id, key_secret = api_key_manager.generate_api_key(
            service_name="payment-service"
        )

        is_valid, error = api_key_manager.verify_api_key(key_id, key_secret)
        assert is_valid is True
        assert error is None

    def test_verify_invalid_api_key(self, api_key_manager):
        """Test verifying invalid API key."""
        is_valid, error = api_key_manager.verify_api_key(
            "sk_invalid", "invalid_secret"
        )

        assert is_valid is False
        assert error is not None

    def test_revoke_api_key(self, api_key_manager):
        """Test revoking API key."""
        key_id, key_secret = api_key_manager.generate_api_key(
            service_name="payment-service"
        )

        # Revoke key
        api_key_manager.revoke_api_key(key_id)

        # Verify it no longer works
        is_valid, error = api_key_manager.verify_api_key(key_id, key_secret)
        assert is_valid is False

    def test_rotate_api_key(self, api_key_manager):
        """Test rotating API key."""
        key_id, key_secret = api_key_manager.generate_api_key(
            service_name="payment-service",
            permissions=["read:payments"],
        )

        new_key_id, new_key_secret = api_key_manager.rotate_api_key(key_id)

        # Old key should be revoked
        is_valid, _ = api_key_manager.verify_api_key(key_id, key_secret)
        assert is_valid is False

        # New key should work
        is_valid, _ = api_key_manager.verify_api_key(new_key_id, new_key_secret)
        assert is_valid is True


# Auth Service Endpoint Tests
class TestAuthServiceEndpoints:
    """Test authentication service endpoints."""

    def test_login_success(self, client):
        """Test successful login."""
        response = client.post(
            "/auth/login",
            json={"username": "testuser", "password": "password123"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    def test_login_invalid_credentials(self, client):
        """Test login with invalid credentials."""
        response = client.post(
            "/auth/login",
            json={"username": "testuser", "password": "wrong_password"},
        )

        assert response.status_code == 401
        assert "Invalid credentials" in response.text

    def test_refresh_token(self, client):
        """Test token refresh."""
        # Login first
        login_response = client.post(
            "/auth/login",
            json={"username": "testuser", "password": "password123"},
        )
        refresh_token = login_response.json()["refresh_token"]

        # Refresh token
        response = client.post(
            "/auth/refresh",
            json={"refresh_token": refresh_token},
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data

    def test_verify_token(self, client):
        """Test token verification."""
        # Login first
        login_response = client.post(
            "/auth/login",
            json={"username": "testuser", "password": "password123"},
        )
        token = login_response.json()["access_token"]

        # Verify token
        response = client.post(
            "/auth/verify",
            json={"token": token},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is True

    def test_get_current_user(self, client):
        """Test getting current user info."""
        # Login first
        login_response = client.post(
            "/auth/login",
            json={"username": "testuser", "password": "password123"},
        )
        token = login_response.json()["access_token"]

        # Get user info
        response = client.get(
            "/users/me",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "testuser"
        assert data["email"] == "test@example.com"

    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
