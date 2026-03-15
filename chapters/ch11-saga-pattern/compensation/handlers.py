"""
Compensation Handlers - Rollback logic for saga steps

This module provides compensation handlers for each saga step.
Compensation is triggered when the saga fails and needs to be rolled back.
"""

import logging
from typing import Dict, Any, Callable, Optional
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class CompensationType(str, Enum):
    """Types of compensation"""
    RELEASE_INVENTORY = "release_inventory"
    REFUND_PAYMENT = "refund_payment"
    CANCEL_ORDER = "cancel_order"


@dataclass
class CompensationRequest:
    """Request to compensate a saga step"""
    saga_id: str
    compensation_type: CompensationType
    context: Dict[str, Any]


@dataclass
class CompensationResult:
    """Result of compensation"""
    success: bool
    message: str
    compensation_type: CompensationType


class CompensationHandler:
    """Handles compensation for saga steps"""

    def __init__(self):
        self.handlers: Dict[CompensationType, Callable] = {
            CompensationType.RELEASE_INVENTORY: self._release_inventory,
            CompensationType.REFUND_PAYMENT: self._refund_payment,
            CompensationType.CANCEL_ORDER: self._cancel_order,
        }

    async def compensate(
        self,
        request: CompensationRequest
    ) -> CompensationResult:
        """Execute compensation for a saga step"""

        handler = self.handlers.get(request.compensation_type)

        if not handler:
            logger.error(f"No handler for {request.compensation_type}")
            return CompensationResult(
                success=False,
                message=f"No handler for {request.compensation_type.value}",
                compensation_type=request.compensation_type,
            )

        try:
            logger.info(
                f"Executing compensation: {request.compensation_type.value} "
                f"for saga {request.saga_id}"
            )

            result = await handler(request.saga_id, request.context)

            logger.info(
                f"Compensation successful: {request.compensation_type.value} "
                f"for saga {request.saga_id}"
            )

            return CompensationResult(
                success=True,
                message=result.get("message", "Compensation completed"),
                compensation_type=request.compensation_type,
            )

        except Exception as e:
            logger.error(
                f"Compensation failed: {request.compensation_type.value} - {e}"
            )

            return CompensationResult(
                success=False,
                message=f"Compensation failed: {str(e)}",
                compensation_type=request.compensation_type,
            )

    async def _release_inventory(
        self,
        saga_id: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Release reserved inventory"""

        order_id = context.get("order_id")
        items = context.get("items", [])

        if not order_id:
            raise ValueError("order_id not in context")

        logger.info(
            f"Releasing {len(items)} items for order {order_id}"
        )

        # Simulate inventory release
        for item in items:
            product_id = item.get("product_id")
            quantity = item.get("quantity")
            logger.info(f"Released {quantity} units of {product_id}")

        return {
            "message": f"Released inventory for order {order_id}",
            "released_items": len(items),
        }

    async def _refund_payment(
        self,
        saga_id: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Refund payment"""

        order_id = context.get("order_id")
        transaction_id = context.get("transaction_id")
        amount = context.get("amount")

        if not all([order_id, transaction_id, amount]):
            raise ValueError("Missing required fields for refund")

        logger.info(
            f"Processing refund of ${amount} for transaction {transaction_id}"
        )

        # Simulate refund processing
        refund_id = f"refund-{saga_id[:8]}"

        logger.info(
            f"Refund processed: {refund_id} for order {order_id}"
        )

        return {
            "message": f"Refunded ${amount} to customer",
            "refund_id": refund_id,
            "amount": amount,
        }

    async def _cancel_order(
        self,
        saga_id: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Cancel order"""

        order_id = context.get("order_id")

        if not order_id:
            raise ValueError("order_id not in context")

        logger.info(f"Cancelling order {order_id}")

        # Simulate order cancellation
        context["order_cancelled"] = True

        logger.info(f"Order {order_id} cancelled")

        return {
            "message": f"Cancelled order {order_id}",
            "order_id": order_id,
            "status": "cancelled",
        }


class CompensationOrchestrator:
    """Orchestrates compensation across multiple steps"""

    def __init__(self):
        self.handler = CompensationHandler()
        self.compensation_history: Dict[str, list] = {}

    async def compensate_steps(
        self,
        saga_id: str,
        steps_to_compensate: list,
        context: Dict[str, Any]
    ) -> bool:
        """Compensate multiple steps in reverse order"""

        if saga_id not in self.compensation_history:
            self.compensation_history[saga_id] = []

        logger.info(
            f"Starting compensation for {len(steps_to_compensate)} steps "
            f"in saga {saga_id}"
        )

        # Compensate in reverse order
        for step in reversed(steps_to_compensate):
            compensation_type = step.get("compensation_type")
            if not compensation_type:
                continue

            request = CompensationRequest(
                saga_id=saga_id,
                compensation_type=CompensationType(compensation_type),
                context=context,
            )

            result = await self.handler.compensate(request)

            self.compensation_history[saga_id].append(
                {
                    "type": compensation_type,
                    "success": result.success,
                    "message": result.message,
                }
            )

            if not result.success:
                logger.warning(
                    f"Compensation step failed: {compensation_type}"
                )

        logger.info(
            f"Compensation completed for saga {saga_id}"
        )

        return all(
            h.get("success")
            for h in self.compensation_history[saga_id]
        )

    def get_compensation_history(self, saga_id: str) -> list:
        """Get compensation history for a saga"""
        return self.compensation_history.get(saga_id, [])
