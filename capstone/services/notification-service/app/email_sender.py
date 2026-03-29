"""Email sending functionality."""

import logging
from typing import Optional

from app.config import NotificationServiceConfig

logger = logging.getLogger(__name__)
config = NotificationServiceConfig()


class EmailSender:
    """Handles email sending (mock or real)."""

    def __init__(self):
        """Initialize email sender."""
        self.enabled = config.ENABLE_EMAIL_SENDING

    async def send_order_confirmation(
        self, recipient_email: str, order_id: str, total_amount: float
    ) -> bool:
        """
        Send order confirmation email.

        Args:
            recipient_email: Email address
            order_id: Order ID
            total_amount: Order total

        Returns:
            True if sent successfully
        """
        subject = f"Order Confirmation - Order #{order_id}"
        body = f"""
        <h2>Thank you for your order!</h2>
        <p>Order ID: {order_id}</p>
        <p>Total Amount: ${total_amount:.2f}</p>
        <p>Your order has been received and is being processed.</p>
        """

        return await self.send_email(recipient_email, subject, body)

    async def send_payment_receipt(
        self, recipient_email: str, order_id: str, amount: float
    ) -> bool:
        """
        Send payment receipt email.

        Args:
            recipient_email: Email address
            order_id: Order ID
            amount: Amount paid

        Returns:
            True if sent successfully
        """
        subject = f"Payment Receipt - Order #{order_id}"
        body = f"""
        <h2>Payment Received</h2>
        <p>Order ID: {order_id}</p>
        <p>Amount Paid: ${amount:.2f}</p>
        <p>Thank you for your payment. Your order will be shipped soon.</p>
        """

        return await self.send_email(recipient_email, subject, body)

    async def send_shipment_notification(
        self, recipient_email: str, order_id: str, tracking_number: str
    ) -> bool:
        """
        Send shipment notification email.

        Args:
            recipient_email: Email address
            order_id: Order ID
            tracking_number: Tracking number

        Returns:
            True if sent successfully
        """
        subject = f"Shipment Notification - Order #{order_id}"
        body = f"""
        <h2>Your order has been shipped!</h2>
        <p>Order ID: {order_id}</p>
        <p>Tracking Number: {tracking_number}</p>
        <p>You can track your shipment using the tracking number above.</p>
        """

        return await self.send_email(recipient_email, subject, body)

    async def send_email(
        self, recipient: str, subject: str, body: str, is_html: bool = True
    ) -> bool:
        """
        Send an email.

        Args:
            recipient: Email address
            subject: Email subject
            body: Email body
            is_html: Whether body is HTML

        Returns:
            True if sent successfully
        """
        if not self.enabled:
            logger.info(
                f"Email sending disabled. Would send to {recipient}: {subject}"
            )
            return True

        try:
            # Real SMTP implementation would go here
            logger.info(f"Sending email to {recipient}: {subject}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email to {recipient}: {e}")
            return False
