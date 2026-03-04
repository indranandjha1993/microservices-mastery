"""
User Bounded Context - Repository
Repository pattern for user persistence, hiding database details from domain logic.
"""

from abc import ABC, abstractmethod
from typing import Optional, List
from bounded_contexts.user_context.models import User


class IUserRepository(ABC):
    """
    Abstract repository interface for User aggregate.
    Defines contract for user persistence operations.
    """

    @abstractmethod
    async def save(self, user: User) -> None:
        """Save a user to storage."""
        pass

    @abstractmethod
    async def get_by_id(self, user_id: str) -> Optional[User]:
        """Retrieve user by ID."""
        pass

    @abstractmethod
    async def get_by_email(self, email: str) -> Optional[User]:
        """Retrieve user by email address."""
        pass

    @abstractmethod
    async def get_all(self, limit: int = 100, offset: int = 0) -> List[User]:
        """Retrieve all users with pagination."""
        pass

    @abstractmethod
    async def delete(self, user_id: str) -> None:
        """Delete a user."""
        pass

    @abstractmethod
    async def exists(self, user_id: str) -> bool:
        """Check if user exists."""
        pass


class InMemoryUserRepository(IUserRepository):
    """
    In-memory implementation of user repository.
    Useful for testing and development.
    """

    def __init__(self):
        """Initialize in-memory storage."""
        self._users: dict[str, User] = {}

    async def save(self, user: User) -> None:
        """Save user to memory."""
        self._users[user.user_id] = user

    async def get_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID from memory."""
        return self._users.get(user_id)

    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email from memory."""
        for user in self._users.values():
            if str(user.email) == email:
                return user
        return None

    async def get_all(self, limit: int = 100, offset: int = 0) -> List[User]:
        """Get all users with pagination."""
        users_list = list(self._users.values())
        return users_list[offset:offset + limit]

    async def delete(self, user_id: str) -> None:
        """Delete user from memory."""
        if user_id in self._users:
            del self._users[user_id]

    async def exists(self, user_id: str) -> bool:
        """Check if user exists."""
        return user_id in self._users

    def clear(self) -> None:
        """Clear all users (useful for testing)."""
        self._users.clear()


class FileBasedUserRepository(IUserRepository):
    """
    File-based implementation of user repository.
    Persists users as JSON files.
    """

    def __init__(self, storage_path: str = "./users"):
        """Initialize file-based repository."""
        self.storage_path = storage_path
        import os
        os.makedirs(storage_path, exist_ok=True)

    async def save(self, user: User) -> None:
        """Save user to file."""
        import json
        import os
        filepath = os.path.join(self.storage_path, f"{user.user_id}.json")
        data = {
            "user_id": user.user_id,
            "email": str(user.email),
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat(),
            "updated_at": user.updated_at.isoformat(),
        }
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)

    async def get_by_id(self, user_id: str) -> Optional[User]:
        """Get user from file."""
        import json
        import os
        from bounded_contexts.shared.value_objects import Email
        from datetime import datetime

        filepath = os.path.join(self.storage_path, f"{user_id}.json")
        if not os.path.exists(filepath):
            return None

        try:
            with open(filepath, "r") as f:
                data = json.load(f)
            user = User(
                user_id=data["user_id"],
                email=Email(data["email"]),
            )
            user.is_active = data["is_active"]
            user.created_at = datetime.fromisoformat(data["created_at"])
            user.updated_at = datetime.fromisoformat(data["updated_at"])
            return user
        except (json.JSONDecodeError, KeyError, ValueError):
            return None

    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        import os
        import json
        from bounded_contexts.shared.value_objects import Email

        for filename in os.listdir(self.storage_path):
            if not filename.endswith(".json"):
                continue
            user = await self.get_by_id(filename[:-5])
            if user and str(user.email) == email:
                return user
        return None

    async def get_all(self, limit: int = 100, offset: int = 0) -> List[User]:
        """Get all users."""
        import os
        users = []
        for filename in os.listdir(self.storage_path):
            if filename.endswith(".json"):
                user = await self.get_by_id(filename[:-5])
                if user:
                    users.append(user)
        return users[offset:offset + limit]

    async def delete(self, user_id: str) -> None:
        """Delete user file."""
        import os
        filepath = os.path.join(self.storage_path, f"{user_id}.json")
        if os.path.exists(filepath):
            os.remove(filepath)

    async def exists(self, user_id: str) -> bool:
        """Check if user file exists."""
        import os
        filepath = os.path.join(self.storage_path, f"{user_id}.json")
        return os.path.exists(filepath)
