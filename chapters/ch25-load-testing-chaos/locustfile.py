"""Locust load testing for the microservices platform."""

from locust import HttpUser, task, between, events
import random
import json
import logging

logger = logging.getLogger(__name__)


class UserServiceUser(HttpUser):
    """Simulates users interacting with the user service."""

    wait_time = between(1, 5)

    def on_start(self):
        """Initialize user with auth token."""
        self.token = None
        self.user_id = None

    @task(1)
    def register_user(self):
        """Register a new user."""
        username = f"loadtest_{random.randint(1, 999999)}"
        payload = {
            "username": username,
            "email": f"{username}@example.com",
            "password": "LoadTestPass123!",
            "first_name": "Load",
            "last_name": "Test",
        }
        with self.client.post(
            "/api/v1/users/register",
            json=payload,
            catch_response=True,
        ) as response:
            if response.status_code == 201:
                data = response.json()
                self.token = data["access_token"]
                self.user_id = data["user"]["id"]
                response.success()
            else:
                response.failure(f"Unexpected status code: {response.status_code}")

    @task(2)
    def login_user(self):
        """Test user login."""
        payload = {
            "email": "test@example.com",
            "password": "SecurePassword123!",
        }
        with self.client.post(
            "/api/v1/users/login",
            json=payload,
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                data = response.json()
                self.token = data["access_token"]
                response.success()
            else:
                response.failure(f"Login failed: {response.status_code}")

    @task(1)
    def get_current_user(self):
        """Get current user profile."""
        if self.token:
            headers = {"Authorization": f"Bearer {self.token}"}
            with self.client.get(
                "/api/v1/users/me",
                headers=headers,
                catch_response=True,
            ) as response:
                if response.status_code == 200:
                    response.success()
                else:
                    response.failure(f"Get user failed: {response.status_code}")


class ProductServiceUser(HttpUser):
    """Simulates users browsing products."""

    wait_time = between(2, 8)

    @task(5)
    def list_products(self):
        """List all products."""
        with self.client.get(
            "/api/v1/products",
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"List products failed: {response.status_code}")

    @task(3)
    def search_products(self):
        """Search products with filters."""
        queries = [
            {"query": "phone"},
            {"query": "laptop", "min_price": 500},
            {"min_price": 10, "max_price": 100},
        ]
        payload = random.choice(queries)
        with self.client.post(
            "/api/v1/products/search",
            json=payload,
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Search failed: {response.status_code}")

    @task(2)
    def list_categories(self):
        """List product categories."""
        with self.client.get(
            "/api/v1/categories",
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"List categories failed: {response.status_code}")


class OrderServiceUser(HttpUser):
    """Simulates users placing orders."""

    wait_time = between(5, 15)
    order_count = 0

    @task(1)
    def place_order(self):
        """Place a new order."""
        payload = {
            "user_id": f"user-{random.randint(1, 1000)}",
            "items": [
                {
                    "product_id": f"prod-{random.randint(1, 100)}",
                    "quantity": random.randint(1, 5),
                    "price_per_unit": round(random.uniform(10, 100), 2),
                }
            ],
            "total_amount": round(random.uniform(50, 500), 2),
            "currency": "USD",
            "shipping_address": {
                "street": "123 Main St",
                "city": "Springfield",
                "state": "IL",
                "postal_code": "62701",
                "country": "USA",
            },
        }

        with self.client.post(
            "/api/v1/orders",
            json=payload,
            catch_response=True,
        ) as response:
            if response.status_code in [201, 500]:  # Saga may fail
                try:
                    data = response.json()
                    self.order_count += 1
                    logger.info(f"Order placed: {self.order_count}")
                    response.success()
                except json.JSONDecodeError:
                    response.failure("Invalid response JSON")
            else:
                response.failure(f"Order placement failed: {response.status_code}")

    @task(1)
    def list_orders(self):
        """List orders for a user."""
        user_id = f"user-{random.randint(1, 1000)}"
        with self.client.get(
            f"/api/v1/orders/user/{user_id}",
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"List orders failed: {response.status_code}")


class PaymentServiceUser(HttpUser):
    """Simulates payment processing."""

    wait_time = between(3, 10)

    @task(1)
    def process_payment(self):
        """Process a payment."""
        payload = {
            "order_id": f"order-{random.randint(1, 10000)}",
            "user_id": f"user-{random.randint(1, 1000)}",
            "amount": round(random.uniform(10, 500), 2),
            "currency": "USD",
            "payment_method": random.choice(["credit_card", "debit_card", "paypal"]),
        }

        with self.client.post(
            "/api/v1/payments/process",
            json=payload,
            catch_response=True,
        ) as response:
            if response.status_code in [200, 400]:  # 400 for mock failures
                response.success()
            else:
                response.failure(f"Payment processing failed: {response.status_code}")


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Called when test starts."""
    logger.info("Load test started")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Called when test stops."""
    logger.info("Load test stopped")
    logger.info(f"Total requests: {environment.stats.total.num_requests}")
    logger.info(f"Total failures: {environment.stats.total.num_failures}")
    logger.info(f"Average response time: {environment.stats.total.avg_response_time}ms")
