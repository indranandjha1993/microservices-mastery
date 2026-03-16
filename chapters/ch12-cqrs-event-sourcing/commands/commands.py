"""
Command Definitions for CQRS

Commands represent requests to change state in the system.
"""

from typing import Optional, List
from dataclasses import dataclass
from datetime import datetime, timezone
import uuid


@dataclass
class Command:
    """Base command class"""
    command_id: str = None
    timestamp: datetime = None
    user_id: str = None
    aggregate_id: str = None

    def __post_init__(self):
        if self.command_id is None:
            self.command_id = str(uuid.uuid4())
        if self.timestamp is None:
            self.timestamp = datetime.now(timezone.utc)


@dataclass
class CreateOrderCommand(Command):
    """Command to create an order"""
    aggregate_id: str = None
    user_id: str = None
    items: List[dict] = None
    total_amount: float = 0.0
    shipping_address: str = None

    def __post_init__(self):
        super().__post_init__()
        if self.aggregate_id is None:
            self.aggregate_id = str(uuid.uuid4())


@dataclass
class UpdateOrderCommand(Command):
    """Command to update an order"""
    order_id: str = None
    status: Optional[str] = None
    items: Optional[List[dict]] = None
    total_amount: Optional[float] = None

    def __post_init__(self):
        super().__post_init__()
        self.aggregate_id = self.order_id


@dataclass
class CancelOrderCommand(Command):
    """Command to cancel an order"""
    order_id: str = None
    reason: str = None

    def __post_init__(self):
        super().__post_init__()
        self.aggregate_id = self.order_id


@dataclass
class ReserveInventoryCommand(Command):
    """Command to reserve inventory"""
    product_id: str = None
    quantity: int = 0
    order_id: str = None

    def __post_init__(self):
        super().__post_init__()
        self.aggregate_id = self.product_id


@dataclass
class ProcessPaymentCommand(Command):
    """Command to process payment"""
    order_id: str = None
    user_id: str = None
    amount: float = 0.0
    payment_method: str = None

    def __post_init__(self):
        super().__post_init__()
        self.aggregate_id = self.order_id


@dataclass
class ShipOrderCommand(Command):
    """Command to ship an order"""
    order_id: str = None
    shipping_provider: str = None
    tracking_number: str = None

    def __post_init__(self):
        super().__post_init__()
        self.aggregate_id = self.order_id
