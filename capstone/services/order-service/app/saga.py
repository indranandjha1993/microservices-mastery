"""Saga orchestrator for order processing."""

import logging
import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
import httpx

from app.config import OrderServiceConfig
from app.models import Order, OrderStatus
from app.repository import OrderRepository, OrderSagaRepository

logger = logging.getLogger(__name__)
config = OrderServiceConfig()


class OrderSagaOrchestrator:
    """Orchestrates the order processing saga."""

    def __init__(self, session: AsyncSession):
        """Initialize orchestrator."""
        self.session = session
        self.order_repo = OrderRepository(session)
        self.saga_repo = OrderSagaRepository(session)
        self.http_client = httpx.AsyncClient(timeout=30.0)

    async def close(self):
        """Close HTTP client."""
        await self.http_client.aclose()

    async def execute_order_saga(self, order_id: str) -> bool:
        """
        Execute the complete order processing saga.

        Steps:
        1. Validate order
        2. Reserve inventory
        3. Process payment
        4. Confirm order

        Args:
            order_id: The order ID to process

        Returns:
            True if saga completed successfully, False otherwise
        """
        order = await self.order_repo.get_by_id(order_id)
        if not order:
            logger.error(f"Order {order_id} not found")
            return False

        try:
            # Step 1: Validate Order
            logger.info(f"Starting saga for order {order_id}")
            validate_step = await self.saga_repo.create_step(order_id, "validate_order")

            if not await self._validate_order(order):
                await self.saga_repo.fail_step(validate_step.id, "Order validation failed")
                await self._compensate_order(order_id)
                return False

            await self.saga_repo.complete_step(validate_step.id)

            # Step 2: Reserve Inventory
            reserve_step = await self.saga_repo.create_step(
                order_id, "reserve_inventory"
            )

            if not await self._reserve_inventory(order):
                await self.saga_repo.fail_step(reserve_step.id, "Inventory reservation failed")
                await self._compensate_order(order_id)
                return False

            await self.saga_repo.complete_step(reserve_step.id)

            # Step 3: Process Payment
            payment_step = await self.saga_repo.create_step(
                order_id, "process_payment"
            )

            if not await self._process_payment(order):
                await self.saga_repo.fail_step(payment_step.id, "Payment processing failed")
                await self._release_inventory(order)
                await self._compensate_order(order_id)
                return False

            await self.saga_repo.complete_step(payment_step.id)

            # Step 4: Confirm Order
            confirm_step = await self.saga_repo.create_step(
                order_id, "confirm_order"
            )

            if not await self._confirm_order(order):
                await self.saga_repo.fail_step(confirm_step.id, "Order confirmation failed")
                await self._release_inventory(order)
                await self._compensate_order(order_id)
                return False

            await self.saga_repo.complete_step(confirm_step.id)

            logger.info(f"Saga completed successfully for order {order_id}")
            return True

        except Exception as e:
            logger.error(f"Saga execution failed for order {order_id}: {e}", exc_info=True)
            await self._compensate_order(order_id)
            return False

    async def _validate_order(self, order: Order) -> bool:
        """Validate order details."""
        logger.info(f"Validating order {order.id}")
        # Validate that order has items and valid amount
        items = await self.order_repo.get_items(str(order.id))
        return len(items) > 0 and order.total_amount > 0

    async def _reserve_inventory(self, order: Order) -> bool:
        """Reserve inventory for order items."""
        logger.info(f"Reserving inventory for order {order.id}")
        try:
            items = await self.order_repo.get_items(str(order.id))

            for item in items:
                response = await self.http_client.post(
                    f"{config.PRODUCT_SERVICE_URL}/api/v1/inventory/{item.product_id}/reserve",
                    params={"quantity": item.quantity},
                )

                if response.status_code != 200:
                    logger.error(
                        f"Failed to reserve inventory for product {item.product_id}: {response.text}"
                    )
                    return False

            return True
        except Exception as e:
            logger.error(f"Inventory reservation error: {e}", exc_info=True)
            return False

    async def _release_inventory(self, order: Order) -> bool:
        """Release reserved inventory (compensating transaction)."""
        logger.info(f"Releasing inventory for order {order.id}")
        try:
            items = await self.order_repo.get_items(str(order.id))

            for item in items:
                response = await self.http_client.post(
                    f"{config.PRODUCT_SERVICE_URL}/api/v1/inventory/{item.product_id}/release",
                    params={"quantity": item.quantity},
                )

                if response.status_code != 200:
                    logger.error(
                        f"Failed to release inventory for product {item.product_id}: {response.text}"
                    )

            return True
        except Exception as e:
            logger.error(f"Inventory release error: {e}", exc_info=True)
            return False

    async def _process_payment(self, order: Order) -> bool:
        """Process payment for the order."""
        logger.info(f"Processing payment for order {order.id}")
        try:
            response = await self.http_client.post(
                f"{config.PAYMENT_SERVICE_URL}/api/v1/payments/process",
                json={
                    "order_id": str(order.id),
                    "user_id": order.user_id,
                    "amount": order.total_amount,
                    "currency": order.currency,
                    "payment_method": "credit_card",
                },
            )

            if response.status_code != 200:
                logger.error(f"Payment processing failed: {response.text}")
                return False

            return True
        except Exception as e:
            logger.error(f"Payment processing error: {e}", exc_info=True)
            return False

    async def _confirm_order(self, order: Order) -> bool:
        """Confirm the order (update status)."""
        logger.info(f"Confirming order {order.id}")
        order.status = OrderStatus.CONFIRMED
        await self.session.flush()
        return True

    async def _compensate_order(self, order_id: str) -> None:
        """Mark order as failed (compensation)."""
        order = await self.order_repo.get_by_id(order_id)
        if order:
            order.status = OrderStatus.FAILED
            await self.session.flush()
