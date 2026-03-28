"""Repository pattern implementation for order data access."""

import uuid
from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models import Order, OrderItem, OrderStatus, OrderSagaStep
from app.schemas import OrderCreate, OrderStatusUpdate


class OrderRepository:
    """Repository for Order model database operations."""

    def __init__(self, session: AsyncSession):
        """Initialize repository."""
        self.session = session

    async def create(self, order_create: OrderCreate) -> Order:
        """Create a new order with items."""
        order = Order(
            id=uuid.uuid4(),
            user_id=order_create.user_id,
            total_amount=order_create.total_amount,
            currency=order_create.currency,
            shipping_address=order_create.shipping_address.model_dump(),
            billing_address=order_create.billing_address.model_dump()
            if order_create.billing_address
            else None,
            notes=order_create.notes,
        )
        self.session.add(order)

        # Create order items
        for item in order_create.items:
            order_item = OrderItem(
                id=uuid.uuid4(),
                order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                price_per_unit=item.price_per_unit,
            )
            self.session.add(order_item)

        await self.session.flush()
        await self.session.refresh(order)
        return order

    async def get_by_id(self, order_id: str) -> Optional[Order]:
        """Get order by ID with items."""
        result = await self.session.execute(
            select(Order)
            .where(Order.id == uuid.UUID(order_id))
            .options(joinedload(Order.items))
        )
        return result.unique().scalars().first()

    async def get_by_user_id(
        self, user_id: str, skip: int = 0, limit: int = 100
    ) -> List[Order]:
        """Get all orders for a user."""
        result = await self.session.execute(
            select(Order)
            .where(Order.user_id == user_id)
            .offset(skip)
            .limit(limit)
            .options(joinedload(Order.items))
        )
        return result.unique().scalars().all()

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[Order]:
        """Get all orders."""
        result = await self.session.execute(
            select(Order).offset(skip).limit(limit).options(joinedload(Order.items))
        )
        return result.unique().scalars().all()

    async def update_status(
        self, order_id: str, status_update: OrderStatusUpdate
    ) -> Optional[Order]:
        """Update order status."""
        order = await self.get_by_id(order_id)
        if not order:
            return None

        order.status = OrderStatus(status_update.status)
        if status_update.notes:
            order.notes = status_update.notes

        await self.session.flush()
        await self.session.refresh(order)
        return order

    async def get_items(self, order_id: str) -> List[OrderItem]:
        """Get items for an order."""
        result = await self.session.execute(
            select(OrderItem).where(OrderItem.order_id == uuid.UUID(order_id))
        )
        return result.scalars().all()


class OrderSagaRepository:
    """Repository for tracking saga orchestration steps."""

    def __init__(self, session: AsyncSession):
        """Initialize repository."""
        self.session = session

    async def create_step(
        self, order_id: str, step_name: str
    ) -> OrderSagaStep:
        """Create a new saga step."""
        saga_step = OrderSagaStep(
            id=uuid.uuid4(),
            order_id=uuid.UUID(order_id),
            step_name=step_name,
            status="pending",
        )
        self.session.add(saga_step)
        await self.session.flush()
        await self.session.refresh(saga_step)
        return saga_step

    async def complete_step(self, step_id: str) -> Optional[OrderSagaStep]:
        """Mark a saga step as completed."""
        result = await self.session.execute(
            select(OrderSagaStep).where(OrderSagaStep.id == uuid.UUID(step_id))
        )
        step = result.scalars().first()

        if not step:
            return None

        step.status = "completed"
        await self.session.flush()
        await self.session.refresh(step)
        return step

    async def fail_step(
        self, step_id: str, error_message: str
    ) -> Optional[OrderSagaStep]:
        """Mark a saga step as failed."""
        result = await self.session.execute(
            select(OrderSagaStep).where(OrderSagaStep.id == uuid.UUID(step_id))
        )
        step = result.scalars().first()

        if not step:
            return None

        step.status = "failed"
        step.error_message = error_message
        await self.session.flush()
        await self.session.refresh(step)
        return step

    async def get_steps(self, order_id: str) -> List[OrderSagaStep]:
        """Get all saga steps for an order."""
        result = await self.session.execute(
            select(OrderSagaStep).where(OrderSagaStep.order_id == uuid.UUID(order_id))
        )
        return result.scalars().all()

    async def get_pending_steps(self, order_id: str) -> List[OrderSagaStep]:
        """Get pending saga steps for an order."""
        result = await self.session.execute(
            select(OrderSagaStep).where(
                (OrderSagaStep.order_id == uuid.UUID(order_id))
                & (OrderSagaStep.status == "pending")
            )
        )
        return result.scalars().all()
