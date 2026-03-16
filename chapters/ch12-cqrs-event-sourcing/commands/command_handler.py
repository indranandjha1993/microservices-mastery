"""
Command Handler - Command-Side Business Logic

This module processes commands and generates events.
"""

import logging
from typing import Dict, Callable, Any, Optional
from datetime import datetime, timezone

from commands import (
    Command, CreateOrderCommand, UpdateOrderCommand,
    CancelOrderCommand, ProcessPaymentCommand
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CommandResult:
    """Result of command execution"""

    def __init__(
        self,
        success: bool,
        message: str = None,
        event: Dict[str, Any] = None,
        error: str = None
    ):
        self.success = success
        self.message = message
        self.event = event
        self.error = error
        self.timestamp = datetime.now(timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "success": self.success,
            "message": self.message,
            "event": self.event,
            "error": self.error,
            "timestamp": self.timestamp.isoformat()
        }


class CommandHandler:
    """Handles commands and generates events"""

    def __init__(self):
        self.handlers: Dict[type, Callable] = {}
        self.validation_rules: Dict[type, Callable] = {}
        self._register_handlers()

    def _register_handlers(self):
        """Register command handlers"""
        self.handlers[CreateOrderCommand] = self.handle_create_order
        self.handlers[UpdateOrderCommand] = self.handle_update_order
        self.handlers[CancelOrderCommand] = self.handle_cancel_order
        self.handlers[ProcessPaymentCommand] = self.handle_process_payment

    def handle(self, command: Command) -> CommandResult:
        """Handle a command"""

        handler = self.handlers.get(type(command))

        if not handler:
            error = f"No handler for command: {type(command).__name__}"
            logger.error(error)
            return CommandResult(False, error=error)

        try:
            # Validate command
            if not self._validate_command(command):
                error = f"Command validation failed: {type(command).__name__}"
                logger.warning(error)
                return CommandResult(False, error=error)

            # Execute handler
            logger.info(f"Executing command: {type(command).__name__}")

            result = handler(command)

            logger.info(f"Command succeeded: {command.command_id}")

            return result

        except Exception as e:
            error = f"Command failed: {str(e)}"
            logger.error(error)
            return CommandResult(False, error=error)

    def _validate_command(self, command: Command) -> bool:
        """Validate command"""

        if not command.command_id:
            logger.warning("Command missing command_id")
            return False

        if not command.timestamp:
            logger.warning("Command missing timestamp")
            return False

        # Type-specific validation
        validator = self.validation_rules.get(type(command))

        if validator:
            return validator(command)

        return True

    def handle_create_order(self, command: CreateOrderCommand) -> CommandResult:
        """Handle create order command"""

        if not command.user_id:
            return CommandResult(False, error="Missing user_id")

        if not command.items or len(command.items) == 0:
            return CommandResult(False, error="Order must have items")

        event = {
            "event_type": "OrderCreated",
            "aggregate_id": command.aggregate_id,
            "user_id": command.user_id,
            "items": command.items,
            "total_amount": command.total_amount,
            "shipping_address": command.shipping_address,
            "timestamp": command.timestamp.isoformat()
        }

        return CommandResult(
            True,
            message=f"Order created: {command.aggregate_id}",
            event=event
        )

    def handle_update_order(self, command: UpdateOrderCommand) -> CommandResult:
        """Handle update order command"""

        if not command.order_id:
            return CommandResult(False, error="Missing order_id")

        event = {
            "event_type": "OrderUpdated",
            "aggregate_id": command.order_id,
            "status": command.status,
            "items": command.items,
            "total_amount": command.total_amount,
            "timestamp": command.timestamp.isoformat()
        }

        return CommandResult(
            True,
            message=f"Order updated: {command.order_id}",
            event=event
        )

    def handle_cancel_order(self, command: CancelOrderCommand) -> CommandResult:
        """Handle cancel order command"""

        if not command.order_id:
            return CommandResult(False, error="Missing order_id")

        event = {
            "event_type": "OrderCancelled",
            "aggregate_id": command.order_id,
            "reason": command.reason,
            "timestamp": command.timestamp.isoformat()
        }

        return CommandResult(
            True,
            message=f"Order cancelled: {command.order_id}",
            event=event
        )

    def handle_process_payment(self, command: ProcessPaymentCommand) -> CommandResult:
        """Handle process payment command"""

        if not command.order_id:
            return CommandResult(False, error="Missing order_id")

        if command.amount <= 0:
            return CommandResult(False, error="Invalid amount")

        event = {
            "event_type": "PaymentProcessed",
            "aggregate_id": command.order_id,
            "user_id": command.user_id,
            "amount": command.amount,
            "payment_method": command.payment_method,
            "timestamp": command.timestamp.isoformat()
        }

        return CommandResult(
            True,
            message=f"Payment processed for order: {command.order_id}",
            event=event
        )


# Demo
if __name__ == "__main__":
    print("=== Command Handler Demo ===\n")

    handler = CommandHandler()

    # Create order command
    create_cmd = CreateOrderCommand(
        user_id="user-123",
        items=[
            {"product_id": "prod-1", "quantity": 2, "price": 99.99},
            {"product_id": "prod-2", "quantity": 1, "price": 49.99}
        ],
        total_amount=249.97,
        shipping_address="123 Main St"
    )

    print("Creating order...\n")
    result = handler.handle(create_cmd)
    print(f"Success: {result.success}")
    print(f"Message: {result.message}")
    print(f"Event: {result.event}\n")

    # Cancel order command
    cancel_cmd = CancelOrderCommand(
        order_id=create_cmd.aggregate_id,
        reason="Changed mind"
    )

    print("Cancelling order...\n")
    result = handler.handle(cancel_cmd)
    print(f"Success: {result.success}")
    print(f"Message: {result.message}")
