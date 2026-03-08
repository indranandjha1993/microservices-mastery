"""
gRPC Example: User Service Client
Client for consuming UserService gRPC API.
"""

import asyncio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class UserServiceClient:
    """
    gRPC client for User Service.
    Demonstrates how services call gRPC endpoints.
    """

    def __init__(self, host: str = "localhost", port: int = 50051):
        """Initialize client."""
        self.host = host
        self.port = port
        logger.info(f"Initializing User Service client: {host}:{port}")

    async def get_user(self, user_id: int) -> dict:
        """
        Call GetUser RPC.
        Returns user information.
        """
        logger.info(f"Calling GetUser({user_id})")
        # In real implementation:
        # async with grpc.aio.secure_channel(...) as channel:
        #     stub = user_pb2_grpc.UserServiceStub(channel)
        #     response = await stub.GetUser(user_pb2.UserId(id=user_id))
        #     return response

        # For demo, return simulated data
        return {
            "id": user_id,
            "name": f"User {user_id}",
            "email": f"user{user_id}@example.com",
            "is_active": True,
        }

    async def list_users(self) -> list:
        """
        Call ListUsers RPC (streaming).
        Returns list of all users.
        """
        logger.info("Calling ListUsers()")
        users = []

        # In real implementation:
        # async with grpc.aio.secure_channel(...) as channel:
        #     stub = user_pb2_grpc.UserServiceStub(channel)
        #     async for user in stub.ListUsers(user_pb2.Empty()):
        #         users.append(user)

        # For demo, return simulated data
        users = [
            {"id": 1, "name": "Alice", "email": "alice@example.com", "is_active": True},
            {"id": 2, "name": "Bob", "email": "bob@example.com", "is_active": True},
            {"id": 3, "name": "Charlie", "email": "charlie@example.com", "is_active": True},
        ]

        return users

    async def create_user(self, name: str, email: str) -> dict:
        """
        Call CreateUser RPC.
        Creates and returns new user.
        """
        logger.info(f"Calling CreateUser({name}, {email})")

        # In real implementation:
        # async with grpc.aio.secure_channel(...) as channel:
        #     stub = user_pb2_grpc.UserServiceStub(channel)
        #     request = user_pb2.CreateUserRequest(name=name, email=email)
        #     response = await stub.CreateUser(request)
        #     return response

        # For demo, return simulated data
        return {
            "id": 4,
            "name": name,
            "email": email,
            "is_active": True,
        }


class OrderService:
    """
    Example Order Service that uses User Service gRPC client.
    """

    def __init__(self, user_service_client: UserServiceClient):
        """Initialize with User Service client."""
        self.user_client = user_service_client

    async def create_order(self, user_id: int, items: list) -> dict:
        """
        Create order after validating user.
        Calls User Service via gRPC.
        """
        logger.info(f"OrderService.create_order({user_id}, ...)")

        # Call gRPC User Service to validate user
        user = await self.user_client.get_user(user_id)
        logger.info(f"Validated user: {user['name']}")

        # Create order
        order = {
            "id": 1001,
            "user_id": user_id,
            "user_name": user["name"],
            "items": items,
            "status": "pending",
        }

        logger.info(f"Order created: {order}")
        return order


async def main():
    """Demonstrate gRPC client usage."""
    print("\n" + "=" * 60)
    print("gRPC User Service Client Example")
    print("=" * 60 + "\n")

    # Create client
    user_client = UserServiceClient(host="localhost", port=50051)

    print("1. Testing GetUser RPC...")
    user = await user_client.get_user(1)
    print(f"   Result: {user}\n")

    print("2. Testing ListUsers RPC (streaming)...")
    users = await user_client.list_users()
    for user in users:
        print(f"   - {user['name']} ({user['email']})")
    print()

    print("3. Testing CreateUser RPC...")
    new_user = await user_client.create_user("Diana", "diana@example.com")
    print(f"   Result: {new_user}\n")

    # Demonstrate service-to-service call
    print("4. Order Service using User Service gRPC client...")
    order_service = OrderService(user_client)
    order = await order_service.create_order(
        user_id=1,
        items=[
            {"product_id": 101, "quantity": 2},
            {"product_id": 102, "quantity": 1},
        ],
    )
    print(f"   Order created: {order}\n")

    print("=" * 60)
    print("Benefits of gRPC:")
    print("  - High performance (binary protocol)")
    print("  - Strongly typed (Protocol Buffers)")
    print("  - Streaming support")
    print("  - Language agnostic")
    print("  - Built-in code generation")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
