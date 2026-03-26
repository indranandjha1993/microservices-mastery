"""Repository pattern implementation for user data access."""

import uuid
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import UUID

from app.models import User, UserRole
from app.schemas import UserCreate, UserUpdate
from app.auth import hash_password


class UserRepository:
    """Repository for User model database operations."""

    def __init__(self, session: AsyncSession):
        """Initialize repository with database session."""
        self.session = session

    async def create(self, user_create: UserCreate) -> User:
        """
        Create a new user.

        Args:
            user_create: User creation schema

        Returns:
            Created User instance

        Raises:
            ValueError: If user with email/username already exists
        """
        # Check if user exists
        existing = await self.get_by_email(user_create.email)
        if existing:
            raise ValueError(f"User with email {user_create.email} already exists")

        existing = await self.get_by_username(user_create.username)
        if existing:
            raise ValueError(f"User with username {user_create.username} already exists")

        user = User(
            id=uuid.uuid4(),
            username=user_create.username,
            email=user_create.email,
            password_hash=hash_password(user_create.password),
            first_name=user_create.first_name,
            last_name=user_create.last_name,
            role=UserRole.USER,
        )

        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def get_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        result = await self.session.execute(select(User).where(User.id == uuid.UUID(user_id)))
        return result.scalars().first()

    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalars().first()

    async def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        result = await self.session.execute(select(User).where(User.username == username))
        return result.scalars().first()

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[User]:
        """Get all users with pagination."""
        result = await self.session.execute(
            select(User).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def update(self, user_id: str, user_update: UserUpdate) -> Optional[User]:
        """Update user by ID."""
        user = await self.get_by_id(user_id)
        if not user:
            return None

        update_data = user_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)

        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def delete(self, user_id: str) -> bool:
        """Delete user by ID (soft delete via is_active)."""
        user = await self.get_by_id(user_id)
        if not user:
            return False

        user.is_active = False
        await self.session.flush()
        return True

    async def verify_email(self, user_id: str) -> Optional[User]:
        """Mark user's email as verified."""
        user = await self.get_by_id(user_id)
        if not user:
            return None

        user.is_verified = True
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def update_last_login(self, user_id: str) -> Optional[User]:
        """Update user's last login timestamp."""
        from datetime import datetime
        user = await self.get_by_id(user_id)
        if not user:
            return None

        user.last_login = datetime.utcnow()
        await self.session.flush()
        await self.session.refresh(user)
        return user
