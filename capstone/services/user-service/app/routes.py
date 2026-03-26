"""API routes for the user service."""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.schemas import UserCreate, UserLogin, UserResponse, TokenResponse, UserUpdate
from app.repository import UserRepository
from app.auth import verify_password, create_access_token, verify_token, extract_bearer_token
from app.events import UserEventPublisher
from app.dependencies import get_session, get_event_publisher

router = APIRouter(prefix="/api/v1/users", tags=["users"])
logger = logging.getLogger(__name__)


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_create: UserCreate,
    session: AsyncSession = Depends(get_session),
    publisher: UserEventPublisher = Depends(get_event_publisher),
) -> TokenResponse:
    """
    Register a new user.

    Args:
        user_create: User registration data
        session: Database session
        publisher: Event publisher

    Returns:
        TokenResponse with access token and user data
    """
    repo = UserRepository(session)

    try:
        user = await repo.create(user_create)
        await session.commit()
    except ValueError as e:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        await session.rollback()
        logger.error(f"Registration error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed",
        )

    # Publish UserCreated event
    await publisher.publish_user_created(user)

    token, expires_in = create_access_token(str(user.id), user.role.value)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserResponse.from_orm(user),
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: UserLogin,
    session: AsyncSession = Depends(get_session),
) -> TokenResponse:
    """
    Login a user.

    Args:
        credentials: Email and password
        session: Database session

    Returns:
        TokenResponse with access token and user data
    """
    repo = UserRepository(session)
    user = await repo.get_by_email(credentials.email)

    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    # Update last login
    await repo.update_last_login(str(user.id))
    await session.commit()

    token, expires_in = create_access_token(str(user.id), user.role.value)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=expires_in,
        user=UserResponse.from_orm(user),
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user(
    authorization: str = None,
    session: AsyncSession = Depends(get_session),
) -> UserResponse:
    """
    Get current authenticated user.

    Args:
        authorization: Authorization header with Bearer token
        session: Database session

    Returns:
        UserResponse with user data
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization header",
        )

    token = extract_bearer_token(authorization)
    payload = verify_token(token)

    repo = UserRepository(session)
    user = await repo.get_by_id(payload.sub)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return UserResponse.from_orm(user)


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    session: AsyncSession = Depends(get_session),
) -> UserResponse:
    """
    Get user by ID.

    Args:
        user_id: User ID
        session: Database session

    Returns:
        UserResponse with user data
    """
    repo = UserRepository(session)
    user = await repo.get_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return UserResponse.from_orm(user)


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_update: UserUpdate,
    session: AsyncSession = Depends(get_session),
    publisher: UserEventPublisher = Depends(get_event_publisher),
) -> UserResponse:
    """
    Update user profile.

    Args:
        user_id: User ID
        user_update: User update data
        session: Database session
        publisher: Event publisher

    Returns:
        UserResponse with updated user data
    """
    repo = UserRepository(session)
    user = await repo.update(user_id, user_update)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    await session.commit()
    await publisher.publish_user_updated(user)

    return UserResponse.from_orm(user)


@router.get("", response_model=list[UserResponse])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    session: AsyncSession = Depends(get_session),
) -> list[UserResponse]:
    """
    List all users with pagination.

    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        session: Database session

    Returns:
        List of UserResponse objects
    """
    repo = UserRepository(session)
    users = await repo.get_all(skip=skip, limit=limit)
    return [UserResponse.from_orm(user) for user in users]
