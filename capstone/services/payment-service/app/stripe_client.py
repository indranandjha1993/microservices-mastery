"""Stripe integration (mock-able for testing)."""

import logging
import uuid
from typing import Optional

logger = logging.getLogger(__name__)


class StripeClient:
    """Mock Stripe client for payment processing."""

    def __init__(self, api_key: str):
        """Initialize Stripe client."""
        self.api_key = api_key
        self.mock_mode = api_key.startswith("sk_test")

    async def process_payment(
        self,
        amount: float,
        currency: str,
        payment_method: str,
        order_id: str,
    ) -> dict:
        """
        Process a payment.

        Args:
            amount: Payment amount
            currency: Currency code
            payment_method: Payment method
            order_id: Order ID for tracking

        Returns:
            Dictionary with transaction details
        """
        if self.mock_mode:
            # Mock Stripe behavior for testing
            transaction_id = f"ch_test_{uuid.uuid4().hex[:12]}"
            logger.info(f"Processing mock payment: {order_id} - {amount} {currency}")

            # Simulate success (90%) or failure (10%)
            import random
            if random.random() < 0.9:
                return {
                    "success": True,
                    "transaction_id": transaction_id,
                    "amount": amount,
                    "currency": currency,
                    "status": "completed",
                }
            else:
                return {
                    "success": False,
                    "error": "Mock payment declined",
                    "status": "failed",
                }
        else:
            # Real Stripe API call would go here
            logger.error("Real Stripe API calls not implemented in this mock")
            return {
                "success": False,
                "error": "Real Stripe API not configured",
                "status": "failed",
            }

    async def refund_payment(
        self,
        transaction_id: str,
        amount: Optional[float] = None,
    ) -> dict:
        """
        Refund a payment.

        Args:
            transaction_id: Original transaction ID
            amount: Amount to refund (None = full refund)

        Returns:
            Dictionary with refund details
        """
        if self.mock_mode:
            logger.info(f"Processing mock refund: {transaction_id}")
            return {
                "success": True,
                "refund_id": f"re_test_{uuid.uuid4().hex[:12]}",
                "amount": amount,
                "status": "refunded",
            }
        else:
            logger.error("Real Stripe API calls not implemented in this mock")
            return {
                "success": False,
                "error": "Real Stripe API not configured",
                "status": "failed",
            }

    async def validate_payment_method(self, payment_method: str) -> bool:
        """Validate a payment method."""
        # Basic validation
        valid_methods = ["credit_card", "debit_card", "paypal", "bank_transfer"]
        return payment_method.lower() in valid_methods
