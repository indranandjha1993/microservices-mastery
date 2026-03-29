"""Repository pattern for payment data access."""

import uuid
from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Payment, Transaction, PaymentStatus
from app.schemas import PaymentRequest


class PaymentRepository:
    """Repository for Payment model database operations."""

    def __init__(self, session: AsyncSession):
        """Initialize repository."""
        self.session = session

    async def create(self, payment_request: PaymentRequest) -> Payment:
        """Create a new payment record."""
        payment = Payment(
            id=uuid.uuid4(),
            order_id=payment_request.order_id,
            user_id=payment_request.user_id,
            amount=payment_request.amount,
            currency=payment_request.currency,
            payment_method=payment_request.payment_method,
        )
        self.session.add(payment)
        await self.session.flush()
        await self.session.refresh(payment)
        return payment

    async def get_by_id(self, payment_id: str) -> Optional[Payment]:
        """Get payment by ID."""
        result = await self.session.execute(
            select(Payment).where(Payment.id == uuid.UUID(payment_id))
        )
        return result.scalars().first()

    async def get_by_order_id(self, order_id: str) -> Optional[Payment]:
        """Get payment by order ID."""
        result = await self.session.execute(
            select(Payment).where(Payment.order_id == order_id)
        )
        return result.scalars().first()

    async def get_by_user_id(
        self, user_id: str, skip: int = 0, limit: int = 100
    ) -> List[Payment]:
        """Get all payments for a user."""
        result = await self.session.execute(
            select(Payment)
            .where(Payment.user_id == user_id)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def update_status(
        self, payment_id: str, status: PaymentStatus, transaction_id: Optional[str] = None
    ) -> Optional[Payment]:
        """Update payment status."""
        payment = await self.get_by_id(payment_id)
        if not payment:
            return None

        payment.status = status
        if transaction_id:
            payment.transaction_id = transaction_id

        await self.session.flush()
        await self.session.refresh(payment)
        return payment

    async def set_error(self, payment_id: str, error_message: str) -> Optional[Payment]:
        """Set error message on payment."""
        payment = await self.get_by_id(payment_id)
        if not payment:
            return None

        payment.status = PaymentStatus.FAILED
        payment.error_message = error_message
        await self.session.flush()
        await self.session.refresh(payment)
        return payment


class TransactionRepository:
    """Repository for Transaction model database operations."""

    def __init__(self, session: AsyncSession):
        """Initialize repository."""
        self.session = session

    async def create(
        self,
        payment_id: str,
        status: str,
        amount: float,
        transaction_id: Optional[str] = None,
        message: Optional[str] = None,
    ) -> Transaction:
        """Create a new transaction record."""
        transaction = Transaction(
            id=uuid.uuid4(),
            payment_id=uuid.UUID(payment_id),
            transaction_id=transaction_id,
            status=status,
            amount=amount,
            message=message,
        )
        self.session.add(transaction)
        await self.session.flush()
        await self.session.refresh(transaction)
        return transaction

    async def get_by_payment_id(self, payment_id: str) -> List[Transaction]:
        """Get all transactions for a payment."""
        result = await self.session.execute(
            select(Transaction).where(Transaction.payment_id == uuid.UUID(payment_id))
        )
        return result.scalars().all()

    async def get_by_transaction_id(self, transaction_id: str) -> Optional[Transaction]:
        """Get transaction by external transaction ID."""
        result = await self.session.execute(
            select(Transaction).where(Transaction.transaction_id == transaction_id)
        )
        return result.scalars().first()
