"""API routes for the order service."""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas import OrderCreate, OrderResponse, OrderStatusUpdate
from app.repository import OrderRepository
from app.saga import OrderSagaOrchestrator
from app.events import OrderEventPublisher
from app.dependencies import get_session, get_event_publisher

router = APIRouter(prefix="/api/v1/orders", tags=["orders"])
logger = logging.getLogger(__name__)


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    order_create: OrderCreate,
    session: AsyncSession = Depends(get_session),
    publisher: OrderEventPublisher = Depends(get_event_publisher),
) -> OrderResponse:
    """
    Create a new order and start the processing saga.

    Args:
        order_create: Order creation data
        session: Database session
        publisher: Event publisher

    Returns:
        OrderResponse with the created order
    """
    repo = OrderRepository(session)

    try:
        order = await repo.create(order_create)
        await session.commit()

        # Publish OrderPlaced event
        await publisher.publish_order_placed(order)

        # Start order processing saga asynchronously
        saga = OrderSagaOrchestrator(session)
        success = await saga.execute_order_saga(str(order.id))
        await saga.close()

        if success:
            await publisher.publish_order_confirmed(order)
            await session.commit()

        return OrderResponse.from_orm(order)

    except Exception as e:
        await session.rollback()
        logger.error(f"Order creation error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Order creation failed",
        )


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: str,
    session: AsyncSession = Depends(get_session),
) -> OrderResponse:
    """
    Get order by ID.

    Args:
        order_id: Order ID
        session: Database session

    Returns:
        OrderResponse with order data
    """
    repo = OrderRepository(session)
    order = await repo.get_by_id(order_id)

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    return OrderResponse.from_orm(order)


@router.get("/user/{user_id}", response_model=list[OrderResponse])
async def get_user_orders(
    user_id: str,
    skip: int = 0,
    limit: int = 100,
    session: AsyncSession = Depends(get_session),
) -> list[OrderResponse]:
    """
    Get all orders for a user.

    Args:
        user_id: User ID
        skip: Number of records to skip
        limit: Maximum number of records
        session: Database session

    Returns:
        List of OrderResponse objects
    """
    repo = OrderRepository(session)
    orders = await repo.get_by_user_id(user_id, skip, limit)
    return [OrderResponse.from_orm(order) for order in orders]


@router.put("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: str,
    status_update: OrderStatusUpdate,
    session: AsyncSession = Depends(get_session),
    publisher: OrderEventPublisher = Depends(get_event_publisher),
) -> OrderResponse:
    """
    Update order status.

    Args:
        order_id: Order ID
        status_update: New status data
        session: Database session
        publisher: Event publisher

    Returns:
        OrderResponse with updated order
    """
    repo = OrderRepository(session)
    order = await repo.update_status(order_id, status_update)

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found",
        )

    await session.commit()

    # Publish appropriate event based on status
    if status_update.status == "cancelled":
        await publisher.publish_order_cancelled(order, status_update.notes or "No reason provided")

    return OrderResponse.from_orm(order)


@router.get("", response_model=list[OrderResponse])
async def list_orders(
    skip: int = 0,
    limit: int = 100,
    session: AsyncSession = Depends(get_session),
) -> list[OrderResponse]:
    """
    List all orders.

    Args:
        skip: Number of records to skip
        limit: Maximum number of records
        session: Database session

    Returns:
        List of OrderResponse objects
    """
    repo = OrderRepository(session)
    orders = await repo.get_all(skip, limit)
    return [OrderResponse.from_orm(order) for order in orders]
