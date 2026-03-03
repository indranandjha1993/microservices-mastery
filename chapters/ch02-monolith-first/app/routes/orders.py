"""
Order management routes.
Handles order creation, retrieval, and status updates.
"""

from typing import Annotated
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, Depends, HTTPException, Query
from app.database import get_session
from app.models import User, Order, Product, order_items_association
from app.schemas import (
    OrderCreate,
    OrderStatusUpdate,
    OrderResponse,
    OrderDetailedResponse,
    OrderListResponse,
)

router = APIRouter(prefix="/orders", tags=["orders"])


async def get_order_from_db(
    order_id: int,
    session: AsyncSession,
) -> Order | None:
    """Helper to fetch order with relationships."""
    query = (
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.user), selectinload(Order.products))
    )
    result = await session.execute(query)
    return result.scalar_one_or_none()


@router.get("/", response_model=OrderListResponse)
async def list_orders(
    session: Annotated[AsyncSession, Depends(get_session)],
    user_id: int | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
) -> OrderListResponse:
    """
    List orders with optional filtering by user.

    - **user_id**: Filter to specific user (optional)
    - **skip**: Number of orders to skip (default: 0)
    - **limit**: Maximum orders to return (default: 10, max: 100)
    """
    query = select(Order)

    # Filter by user if specified
    if user_id is not None:
        query = query.where(Order.user_id == user_id)

    # Get total count
    count_query = select(func.count(Order.id))
    if user_id is not None:
        count_query = count_query.where(Order.user_id == user_id)
    count_result = await session.execute(count_query)
    total = count_result.scalar()

    # Get paginated results
    query = query.options(
        selectinload(Order.user),
        selectinload(Order.products)
    ).offset(skip).limit(limit)
    result = await session.execute(query)
    orders = result.scalars().unique().all()

    return OrderListResponse(
        total=total,
        skip=skip,
        limit=limit,
        items=[OrderResponse.model_validate(o) for o in orders]
    )


@router.get("/{order_id}", response_model=OrderDetailedResponse)
async def get_order(
    order_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> OrderDetailedResponse:
    """
    Get a specific order with full details.

    - **order_id**: The order's unique identifier
    """
    order = await get_order_from_db(order_id, session)

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    return OrderDetailedResponse.model_validate(order)


@router.post("/", response_model=OrderResponse, status_code=201)
async def create_order(
    order_data: OrderCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> OrderResponse:
    """
    Create a new order.

    - **user_id**: ID of the user placing the order
    - **items**: List of product items with quantities
    """
    # Validate user exists
    user_query = select(User).where(User.id == order_data.user_id)
    user_result = await session.execute(user_query)
    user = user_result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Validate and calculate order
    total_price = 0.0
    order_items = []

    for item in order_data.items:
        # Get product
        product_query = select(Product).where(Product.id == item.product_id)
        product_result = await session.execute(product_query)
        product = product_result.scalar_one_or_none()

        if not product:
            raise HTTPException(
                status_code=404,
                detail=f"Product {item.product_id} not found"
            )

        # Check stock availability
        if product.stock < item.quantity:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for product {product.name}. "
                       f"Available: {product.stock}, Requested: {item.quantity}"
            )

        # Update stock
        product.stock -= item.quantity

        # Calculate price
        item_total = product.price * item.quantity
        total_price += item_total
        order_items.append((product, item.quantity, product.price))

    # Create order
    order = Order(
        user_id=order_data.user_id,
        total_price=total_price,
        status='pending',
    )

    # Add products to order with quantity and unit price
    for product, quantity, unit_price in order_items:
        # We need to insert into the association table
        stmt = order_items_association.insert().values(
            order_id=order.id,
            product_id=product.id,
            quantity=quantity,
            unit_price=unit_price
        )

    session.add(order)
    await session.commit()

    # Manually add items to association table
    for product, quantity, unit_price in order_items:
        stmt = order_items_association.insert().values(
            order_id=order.id,
            product_id=product.id,
            quantity=quantity,
            unit_price=unit_price
        )
        await session.execute(stmt)

    await session.commit()
    await session.refresh(order)

    # Reload with relationships
    order = await get_order_from_db(order.id, session)
    return OrderResponse.model_validate(order)


@router.put("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: int,
    status_data: OrderStatusUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> OrderResponse:
    """
    Update order status.

    Valid statuses: pending, confirmed, shipped, delivered, cancelled

    - **order_id**: The order's unique identifier
    - **status**: New order status
    """
    order = await get_order_from_db(order_id, session)

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    # Check if status change is valid
    if order.status == 'cancelled':
        raise HTTPException(status_code=400, detail="Cannot update a cancelled order")

    if order.status == 'delivered' and status_data.status != 'cancelled':
        raise HTTPException(status_code=400, detail="Cannot modify a delivered order")

    order.status = status_data.status
    session.add(order)
    await session.commit()
    await session.refresh(order)

    # Reload with relationships
    order = await get_order_from_db(order.id, session)
    return OrderResponse.model_validate(order)


@router.delete("/{order_id}", status_code=204)
async def delete_order(
    order_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    """
    Cancel/delete an order (only if pending).

    - **order_id**: The order's unique identifier
    """
    order = await get_order_from_db(order_id, session)

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.status != 'pending':
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete order with status '{order.status}'. "
                   "Only pending orders can be deleted."
        )

    # Restore product stock
    for product in order.products:
        # Get quantity from association table
        from sqlalchemy import text
        stmt = text(
            "SELECT quantity FROM order_items WHERE order_id = :order_id AND product_id = :product_id"
        )
        result = await session.execute(stmt, {"order_id": order_id, "product_id": product.id})
        quantity = result.scalar()

        product.stock += quantity
        session.add(product)

    await session.delete(order)
    await session.commit()
