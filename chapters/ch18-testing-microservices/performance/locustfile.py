"""Load testing with Locust."""

from locust import HttpUser, task, between
from locust import events
import json


class UserBehavior(HttpUser):
    """Simulated user behavior for load testing."""

    wait_time = between(1, 3)

    def on_start(self):
        """Called when a Locust user starts."""
        # Login and get token
        response = self.client.post(
            "/auth/login",
            json={
                "username": "testuser",
                "password": "password123",
            },
        )

        if response.status_code == 200:
            self.token = response.json()["access_token"]
            self.headers = {
                "Authorization": f"Bearer {self.token}",
            }
        else:
            self.token = None
            self.headers = {}

    @task(3)
    def get_user_profile(self):
        """GET user profile endpoint."""
        self.client.get(
            "/users/me",
            headers=self.headers,
            name="/users/me",
        )

    @task(2)
    def list_orders(self):
        """GET orders list endpoint."""
        self.client.get(
            "/orders",
            headers=self.headers,
            name="/orders",
        )

    @task(1)
    def create_order(self):
        """POST create order endpoint."""
        self.client.post(
            "/orders",
            json={
                "items": [
                    {
                        "product_id": "prod-1",
                        "quantity": 2,
                        "unit_price": 50.0,
                    },
                ],
                "shipping_address": {
                    "street": "123 Main St",
                    "city": "Example",
                    "state": "CA",
                    "zip_code": "12345",
                },
            },
            headers=self.headers,
            name="/orders POST",
        )

    @task(5)
    def health_check(self):
        """GET health check endpoint."""
        self.client.get(
            "/health",
            name="/health",
        )


class AdminBehavior(HttpUser):
    """Simulated admin behavior for load testing."""

    wait_time = between(2, 5)

    def on_start(self):
        """Called when admin user starts."""
        response = self.client.post(
            "/auth/login",
            json={
                "username": "admin",
                "password": "admin123",
            },
        )

        if response.status_code == 200:
            self.token = response.json()["access_token"]
            self.headers = {
                "Authorization": f"Bearer {self.token}",
            }
        else:
            self.token = None
            self.headers = {}

    @task(2)
    def get_users(self):
        """GET users list endpoint (admin only)."""
        self.client.get(
            "/users",
            headers=self.headers,
            name="/users",
        )

    @task(1)
    def create_user(self):
        """POST create user endpoint (admin only)."""
        self.client.post(
            "/users",
            json={
                "username": f"newuser_{self.env.runner.stats.total.num_requests}",
                "email": f"user{self.env.runner.stats.total.num_requests}@example.com",
                "password": "secure_password_123",
            },
            headers=self.headers,
            name="/users POST",
        )


# Event listeners for detailed reporting
@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Called when load test starts."""
    print(f"Load test started: {environment.runner}")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Called when load test stops."""
    print(f"Load test stopped")

    # Print summary stats
    print("\n" + "="*80)
    print("LOAD TEST SUMMARY")
    print("="*80)

    stats = environment.stats
    print(f"\nTotal Requests: {stats.total.num_requests}")
    print(f"Total Failures: {stats.total.num_failures}")
    print(f"Failure Rate: {stats.total.fail_ratio:.2%}")

    # Request stats
    print("\nTop 10 slowest endpoints:")
    sorted_stats = sorted(
        stats.entries.items(),
        key=lambda x: x[1].avg_response_time,
        reverse=True,
    )

    for name, stat in sorted_stats[:10]:
        print(
            f"  {name}: {stat.avg_response_time:.0f}ms "
            f"(min: {stat.min_response_time:.0f}ms, "
            f"max: {stat.max_response_time:.0f}ms)"
        )

    # Error summary
    if stats.total.num_failures > 0:
        print("\nErrors:")
        for error_key, error_info in stats.errors.items():
            print(f"  {error_key}: {error_info.occurrences}")


# Example usage:
# locust -f locustfile.py --host=http://localhost:8000 -u 100 -r 10 -t 60s
