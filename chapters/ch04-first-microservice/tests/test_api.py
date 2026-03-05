"""
API Tests
Integration tests for User Service endpoints.
"""

import pytest


@pytest.mark.asyncio
class TestHealth:
    """Health check endpoint tests."""

    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data

    def test_readiness_check(self, client):
        """Test readiness probe."""
        response = client.get("/ready")
        assert response.status_code == 200

        data = response.json()
        assert data["ready"] is True


@pytest.mark.asyncio
class TestUsers:
    """User management endpoint tests."""

    def test_create_user(self, client):
        """Test creating a user."""
        response = client.post(
            "/api/v1/users/",
            json={
                "email": "john@example.com",
                "full_name": "John Doe",
            },
        )
        assert response.status_code == 201

        data = response.json()
        assert data["email"] == "john@example.com"
        assert data["full_name"] == "John Doe"
        assert data["is_active"] is True
        assert "id" in data
        assert "created_at" in data

    def test_create_user_duplicate_email(self, client):
        """Test creating user with duplicate email."""
        email = "jane@example.com"

        # Create first user
        response1 = client.post(
            "/api/v1/users/",
            json={"email": email, "full_name": "Jane Doe"},
        )
        assert response1.status_code == 201

        # Try to create second user with same email
        response2 = client.post(
            "/api/v1/users/",
            json={"email": email, "full_name": "Jane Smith"},
        )
        assert response2.status_code == 409

        data = response2.json()
        assert data["error"]["code"] == "USER_ALREADY_EXISTS"

    def test_create_user_invalid_email(self, client):
        """Test creating user with invalid email."""
        response = client.post(
            "/api/v1/users/",
            json={
                "email": "invalid-email",
                "full_name": "Test User",
            },
        )
        assert response.status_code == 422  # Pydantic validation error

    def test_list_users(self, client):
        """Test listing users."""
        # Create users
        for i in range(3):
            client.post(
                "/api/v1/users/",
                json={
                    "email": f"user{i}@example.com",
                    "full_name": f"User {i}",
                },
            )

        # List users
        response = client.get("/api/v1/users/")
        assert response.status_code == 200

        data = response.json()
        assert data["total"] == 3
        assert data["skip"] == 0
        assert data["limit"] == 10
        assert len(data["items"]) == 3

    def test_list_users_pagination(self, client):
        """Test user pagination."""
        # Create 15 users
        for i in range(15):
            client.post(
                "/api/v1/users/",
                json={
                    "email": f"user{i}@example.com",
                    "full_name": f"User {i}",
                },
            )

        # Get first page
        response = client.get("/api/v1/users/?skip=0&limit=10")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 15
        assert len(data["items"]) == 10

        # Get second page
        response = client.get("/api/v1/users/?skip=10&limit=10")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 15
        assert len(data["items"]) == 5

    def test_get_user(self, client):
        """Test getting a user."""
        # Create user
        create_response = client.post(
            "/api/v1/users/",
            json={
                "email": "test@example.com",
                "full_name": "Test User",
            },
        )
        user_id = create_response.json()["id"]

        # Get user
        response = client.get(f"/api/v1/users/{user_id}")
        assert response.status_code == 200

        data = response.json()
        assert data["id"] == user_id
        assert data["email"] == "test@example.com"
        assert data["full_name"] == "Test User"

    def test_get_user_not_found(self, client):
        """Test getting non-existent user."""
        response = client.get("/api/v1/users/99999")
        assert response.status_code == 404

        data = response.json()
        assert data["error"]["code"] == "USER_NOT_FOUND"

    def test_update_user(self, client):
        """Test updating a user."""
        # Create user
        create_response = client.post(
            "/api/v1/users/",
            json={
                "email": "original@example.com",
                "full_name": "Original Name",
            },
        )
        user_id = create_response.json()["id"]

        # Update user
        response = client.put(
            f"/api/v1/users/{user_id}",
            json={
                "full_name": "Updated Name",
                "is_active": False,
            },
        )
        assert response.status_code == 200

        data = response.json()
        assert data["full_name"] == "Updated Name"
        assert data["is_active"] is False
        assert data["email"] == "original@example.com"  # Unchanged

    def test_update_user_email(self, client):
        """Test updating user email."""
        # Create two users
        create1 = client.post(
            "/api/v1/users/",
            json={"email": "user1@example.com", "full_name": "User 1"},
        )
        user1_id = create1.json()["id"]

        client.post(
            "/api/v1/users/",
            json={"email": "user2@example.com", "full_name": "User 2"},
        )

        # Try to update first user's email to second user's email
        response = client.put(
            f"/api/v1/users/{user1_id}",
            json={"email": "user2@example.com"},
        )
        assert response.status_code == 409

    def test_delete_user(self, client):
        """Test deleting a user."""
        # Create user
        create_response = client.post(
            "/api/v1/users/",
            json={
                "email": "delete@example.com",
                "full_name": "Delete Me",
            },
        )
        user_id = create_response.json()["id"]

        # Delete user
        response = client.delete(f"/api/v1/users/{user_id}")
        assert response.status_code == 204

        # Verify user is deleted
        get_response = client.get(f"/api/v1/users/{user_id}")
        assert get_response.status_code == 404

    def test_delete_user_not_found(self, client):
        """Test deleting non-existent user."""
        response = client.delete("/api/v1/users/99999")
        assert response.status_code == 404


@pytest.mark.asyncio
class TestErrors:
    """Error handling tests."""

    def test_error_response_format(self, client):
        """Test error response format."""
        response = client.get("/api/v1/users/99999")
        data = response.json()

        assert "error" in data
        assert "request_id" in data
        assert "code" in data["error"]
        assert "message" in data["error"]
        assert "status_code" in data["error"]

    def test_request_id_in_response(self, client):
        """Test that request ID is returned in response."""
        response = client.get("/health")
        assert "X-Request-ID" in response.headers
