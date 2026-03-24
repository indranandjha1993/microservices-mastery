"""Integration tests for API endpoints."""

import pytest
from fastapi.testclient import TestClient


class TestAuthAPI:
    """Test authentication API endpoints."""

    def test_login_success(self, client):
        """Test successful login."""
        response = client.post(
            "/auth/login",
            json={
                "username": "testuser",
                "password": "password123",
            },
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
            json={
                "username": "testuser",
                "password": "wrongpassword",
            },
        )

        assert response.status_code == 401

    def test_refresh_token(self, client, test_user_token):
        """Test token refresh."""
        response = client.post(
            "/auth/login",
            json={
                "username": "testuser",
                "password": "password123",
            },
        )

        refresh_token = response.json()["refresh_token"]

        # Refresh the token
        response = client.post(
            "/auth/refresh",
            json={"refresh_token": refresh_token},
        )

        assert response.status_code == 200
        assert "access_token" in response.json()


class TestUserAPI:
    """Test user API endpoints."""

    def test_get_current_user(self, client, auth_headers):
        """Test getting current user info."""
        response = client.get(
            "/users/me",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "testuser"
        assert data["email"] == "test@example.com"

    def test_get_user_unauthorized(self, client):
        """Test accessing protected endpoint without auth."""
        response = client.get("/users/me")

        assert response.status_code == 401

    def test_create_user_admin(self, client, admin_headers, sample_user_data):
        """Test creating user as admin."""
        response = client.post(
            "/users",
            json=sample_user_data,
            headers=admin_headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["username"] == sample_user_data["username"]
        assert data["email"] == sample_user_data["email"]

    def test_create_user_non_admin(self, client, auth_headers, sample_user_data):
        """Test creating user as non-admin (should fail)."""
        response = client.post(
            "/users",
            json=sample_user_data,
            headers=auth_headers,
        )

        assert response.status_code == 403


class TestOrderAPI:
    """Test order API endpoints."""

    def test_create_order(self, client, auth_headers, sample_order_data):
        """Test creating an order."""
        response = client.post(
            "/orders",
            json=sample_order_data,
            headers=auth_headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert "order_id" in data
        assert data["status"] == "pending"

    def test_get_order(self, client, auth_headers, sample_order_data):
        """Test getting an order."""
        # Create order
        create_response = client.post(
            "/orders",
            json=sample_order_data,
            headers=auth_headers,
        )
        order_id = create_response.json()["order_id"]

        # Get order
        response = client.get(
            f"/orders/{order_id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["order_id"] == order_id

    def test_list_orders(self, client, auth_headers):
        """Test listing orders."""
        response = client.get(
            "/orders",
            headers=auth_headers,
        )

        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestHealthAPI:
    """Test health check endpoints."""

    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ["healthy", "degraded", "unhealthy"]

    def test_readiness_check(self, client):
        """Test readiness check endpoint."""
        response = client.get("/health/ready")

        assert response.status_code == 200

    def test_liveness_check(self, client):
        """Test liveness check endpoint."""
        response = client.get("/health/live")

        assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
