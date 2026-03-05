"""
Repository Pattern
Data access abstraction for User model.
"""

from typing import Optional, List
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import User
from app.exceptions import UserNotFound


class UserRepository:
    """
    Repository for User aggregate.
    Encapsulates all database operations related to users.
    """

    def __init__(self, session: AsyncSession):
        """Initialize repository with database session."""
        self.session = session

    async def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        query = select(User).where(User.id == user_id)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_id_or_raise(self, user_id: int) -> User:
        """Get user by ID, raise if not found."""
        user = await self.get_by_id(user_id)
        if not user:
            raise UserNotFound(user_id)
        return user

    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        query = select(User).where(User.email == email)
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def list_users(
        self,
        skip: int = 0,
        limit: int = 10,
        active_only: bool = False,
    ) -> tuple[List[User], int]:
        """
        List users with pagination.
        Returns tuple of (users, total_count).
        """
        query = select(User)

        if active_only:
            query = query.where(User.is_active == True)

        # Get total count
        count_query = select(func.count(User.id))
        if active_only:
            count_query = count_query.where(User.is_active == True)
        count_result = await self.session.execute(count_query)
        total = count_result.scalar()

        # Get paginated results
        query = query.offset(skip).limit(limit)
        result = await self.session.execute(query)
        users = result.scalars().all()

        return users, total

    async def create(self, email: str, full_name: str) -> User:
        """Create a new user."""
        user = User(email=email, full_name=full_name)
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def update(
        self,
        user_id: int,
        email: Optional[str] = None,
        full_name: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> User:
        """Update user fields."""
        user = await self.get_by_id_or_raise(user_id)

        if email is not None:
            user.email = email
        if full_name is not None:
            user.full_name = full_name
        if is_active is not None:
            user.is_active = is_active

        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def delete(self, user_id: int) -> None:
        """Delete a user."""
        user = await self.get_by_id_or_raise(user_id)
        await self.session.delete(user)
        await self.session.commit()

    async def count(self, active_only: bool = False) -> int:
        """Get total user count."""
        query = select(func.count(User.id))
        if active_only:
            query = query.where(User.is_active == True)
        result = await self.session.execute(query)
        return result.scalar()

    async def exists(self, email: str) -> bool:
        """Check if user with email exists."""
        user = await self.get_by_email(email)
        return user is not None
