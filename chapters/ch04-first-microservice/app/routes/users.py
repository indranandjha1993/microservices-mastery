"""
User Routes
REST API endpoints for user management.
"""

from typing import Annotated
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, Depends, Query, HTTPException
from app.database import get_session
from app.repository import UserRepository
from app.schemas import UserCreate, UserUpdate, UserResponse, UserListResponse
from app.exceptions import UserAlreadyExists, InvalidEmail

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/", response_model=UserListResponse)
async def list_users(
    session: Annotated[AsyncSession, Depends(get_session)],
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    active_only: bool = Query(False),
) -> UserListResponse:
    """
    List users with pagination.

    - **skip**: Number of items to skip
    - **limit**: Maximum number of items (max 100)
    - **active_only**: Filter to active users only
    """
    repo = UserRepository(session)
    users, total = await repo.list_users(
        skip=skip,
        limit=limit,
        active_only=active_only,
    )

    return UserListResponse(
        total=total,
        skip=skip,
        limit=limit,
        items=[UserResponse.model_validate(u) for u in users],
    )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    """
    Get a specific user by ID.

    - **user_id**: The user's unique identifier
    """
    repo = UserRepository(session)
    user = await repo.get_by_id_or_raise(user_id)
    return UserResponse.model_validate(user)


@router.post("/", response_model=UserResponse, status_code=201)
async def create_user(
    user_data: UserCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    """
    Create a new user.

    - **email**: User's email address (unique)
    - **full_name**: User's full name
    """
    repo = UserRepository(session)

    # Check if user already exists
    if await repo.exists(user_data.email):
        raise UserAlreadyExists(user_data.email)

    # Create user
    user = await repo.create(
        email=user_data.email,
        full_name=user_data.full_name,
    )

    return UserResponse.model_validate(user)


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    """
    Update a user's information.

    - **user_id**: The user's unique identifier
    - **email**: New email (optional)
    - **full_name**: New full name (optional)
    - **is_active**: Account status (optional)
    """
    repo = UserRepository(session)

    # Check if email is being changed and new email exists
    if user_data.email:
        existing_user = await repo.get_by_email(user_data.email)
        if existing_user and existing_user.id != user_id:
            raise UserAlreadyExists(user_data.email)

    # Update user
    user = await repo.update(
        user_id=user_id,
        email=user_data.email,
        full_name=user_data.full_name,
        is_active=user_data.is_active,
    )

    return UserResponse.model_validate(user)


@router.delete("/{user_id}", status_code=204)
async def delete_user(
    user_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    """
    Delete a user.

    - **user_id**: The user's unique identifier
    """
    repo = UserRepository(session)
    await repo.delete(user_id)
