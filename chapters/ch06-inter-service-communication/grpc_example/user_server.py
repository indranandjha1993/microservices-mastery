"""
gRPC Example: User Service Server
Implementation of UserService defined in user.proto.
"""

import asyncio
import logging
from typing import AsyncIterator
import grpc
from grpc import aio

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Note: In a real project, generate these from .proto file with:
# python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. user.proto

# For this example, we'll use a simple stub implementation
# In production, use protoc to generate actual stubs


class User:
    """User message (simplified protobuf equivalent)."""

    def __init__(self, id: int, name: str, email: str, is_active: bool = True):
        """Initialize user."""
        self.id = id
        self.name = name
        self.email = email
        self.is_active = is_active

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "is_active": self.is_active,
        }


# In-memory user database
USERS_DB = {
    1: User(1, "Alice", "alice@example.com"),
    2: User(2, "Bob", "bob@example.com"),
    3: User(3, "Charlie", "charlie@example.com"),
}


class UserServicer:
    """
    gRPC UserService implementation.
    Provides high-performance user operations.
    """

    async def GetUser(self, request_id: int) -> User:
        """
        Get a single user by ID.
        Synchronous single request-response.
        """
        logger.info(f"GetUser called for user {request_id}")

        if request_id not in USERS_DB:
            raise grpc.RpcError(
                code=grpc.StatusCode.NOT_FOUND,
                details=f"User {request_id} not found",
            )

        user = USERS_DB[request_id]
        logger.info(f"Returning user {request_id}: {user.name}")
        return user

    async def ListUsers(self) -> AsyncIterator[User]:
        """
        List all users.
        Demonstrates streaming response.
        """
        logger.info("ListUsers called")

        for user in USERS_DB.values():
            logger.info(f"Streaming user {user.id}: {user.name}")
            yield user
            # Simulate some processing time
            await asyncio.sleep(0.1)

    async def CreateUser(self, request_data: dict) -> User:
        """
        Create a new user.
        Takes request data and returns created user.
        """
        name = request_data.get("name")
        email = request_data.get("email")

        logger.info(f"CreateUser called for {name} ({email})")

        # Generate new ID
        new_id = max(USERS_DB.keys()) + 1
        user = User(new_id, name, email)
        USERS_DB[new_id] = user

        logger.info(f"User created with ID {new_id}")
        return user


async def serve():
    """
    Start gRPC server.
    In a real implementation, this would use grpc.aio.
    For this example, we show the structure.
    """
    logger.info("Starting User Service gRPC server on port 50051...")

    # In production with real protobuf:
    # server = grpc.aio.server()
    # user_pb2_grpc.add_UserServiceServicer_to_server(
    #     UserServicer(), server
    # )
    # server.add_insecure_port('[::]:50051')
    # await server.start()
    # await server.wait_for_termination()

    # For demonstration, show what the service does
    servicer = UserServicer()

    print("\nUser Service gRPC Server")
    print("=" * 50)
    print("Available RPCs:")
    print("  GetUser(UserId) -> User")
    print("    Get user by ID")
    print("  ListUsers(Empty) -> stream User")
    print("    List all users (streaming)")
    print("  CreateUser(CreateUserRequest) -> User")
    print("    Create a new user")
    print("=" * 50)

    # Simulate some RPC calls
    print("\nSimulating RPC calls...")

    # GetUser
    try:
        user = await servicer.GetUser(1)
        print(f"GetUser(1) -> {user.to_dict()}")
    except Exception as e:
        print(f"GetUser(1) -> Error: {e}")

    # ListUsers
    print("\nListUsers() ->")
    async for user in servicer.ListUsers():
        print(f"  {user.to_dict()}")

    # CreateUser
    try:
        new_user = await servicer.CreateUser({
            "name": "Diana",
            "email": "diana@example.com",
        })
        print(f"\nCreateUser(...) -> {new_user.to_dict()}")
    except Exception as e:
        print(f"CreateUser(...) -> Error: {e}")

    print("\nServer would continue running and accepting requests...")


if __name__ == "__main__":
    asyncio.run(serve())
