"""
User Bounded Context - Domain Service
Orchestrates user-related business logic and operations.
"""

from typing import Optional
from bounded_contexts.user_context.models import User
from bounded_contexts.user_context.repository import IUserRepository
from bounded_contexts.shared.value_objects import Email, Address, PersonName


class UserDomainService:
    """
    Domain service for user operations.
    Coordinates between user aggregates and repositories.
    """

    def __init__(self, repository: IUserRepository):
        """Initialize user domain service."""
        self.repository = repository

    async def create_user(
        self,
        user_id: str,
        email: Email,
        name: Optional[PersonName] = None,
    ) -> User:
        """
        Create a new user.

        Raises ValueError if user with same email already exists.
        """
        # Check if user with same email exists
        existing_user = await self.repository.get_by_email(str(email))
        if existing_user:
            raise ValueError(f"User with email {email} already exists")

        # Create new user
        user = User(user_id=user_id, email=email, name=name)
        await self.repository.save(user)
        return user

    async def update_user_email(
        self,
        user_id: str,
        new_email: Email,
    ) -> User:
        """
        Update user's email address.

        Raises ValueError if:
        - User not found
        - New email already in use
        - New email is same as current
        """
        user = await self.repository.get_by_id(user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")

        # Check if new email is already in use
        existing_user = await self.repository.get_by_email(str(new_email))
        if existing_user and existing_user.user_id != user_id:
            raise ValueError(f"Email {new_email} is already in use")

        user.update_email(new_email)
        await self.repository.save(user)
        return user

    async def update_user_address(
        self,
        user_id: str,
        new_address: Address,
    ) -> User:
        """
        Update user's address.

        Raises ValueError if user not found or address is invalid.
        """
        user = await self.repository.get_by_id(user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")

        user.update_address(new_address)
        await self.repository.save(user)
        return user

    async def deactivate_user(self, user_id: str) -> User:
        """
        Deactivate user account.

        Raises ValueError if user not found or already inactive.
        """
        user = await self.repository.get_by_id(user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")

        user.deactivate()
        await self.repository.save(user)
        return user

    async def reactivate_user(self, user_id: str) -> User:
        """
        Reactivate user account.

        Raises ValueError if user not found or already active.
        """
        user = await self.repository.get_by_id(user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")

        user.reactivate()
        await self.repository.save(user)
        return user

    async def get_user(self, user_id: str) -> Optional[User]:
        """Retrieve a user by ID."""
        return await self.repository.get_by_id(user_id)

    async def delete_user(self, user_id: str) -> None:
        """Delete a user account."""
        user = await self.repository.get_by_id(user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")
        await self.repository.delete(user_id)
