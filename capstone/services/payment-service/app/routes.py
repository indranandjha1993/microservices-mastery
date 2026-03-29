"""API routes for the payment service."""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas import PaymentRequest, PaymentResponse, PaymentRefundRequest
from app.repository import PaymentRepository, TransactionRepository
from app.models import PaymentStatus
from app.stripe_client import StripeClient
from app.events import PaymentEventPublisher
from app.config import PaymentServiceConfig
from app.dependencies import get_session, get_event_publisher

router = APIRouter(prefix="/api/v1/payments", tags=["payments"])
logger = logging.getLogger(__name__)
config = PaymentServiceConfig()
stripe = StripeClient(config.STRIPE_API_KEY)


@router.post("/process", response_model=PaymentResponse, status_code=status.HTTP_200_OK)
async def process_payment(
    payment_request: PaymentRequest,
    session: AsyncSession = Depends(get_session),
    publisher: PaymentEventPublisher = Depends(get_event_publisher),
) -> PaymentResponse:
    """
    Process a payment.

    Args:
        payment_request: Payment details
        session: Database session
        publisher: Event publisher

    Returns:
        PaymentResponse with payment details
    """
    repo = PaymentRepository(session)
    trans_repo = TransactionRepository(session)

    try:
        # Create payment record
        payment = await repo.create(payment_request)
        await session.commit()

        # Publish initiated event
        await publisher.publish_payment_initiated(payment)

        # Validate payment method
        if not await stripe.validate_payment_method(payment_request.payment_method):
            raise ValueError("Invalid payment method")

        # Process with payment gateway (Stripe)
        result = await stripe.process_payment(
            amount=payment.amount,
            currency=payment.currency,
            payment_method=payment.payment_method,
            order_id=payment.order_id,
        )

        if result.get("success"):
            # Update payment status
            payment = await repo.update_status(
                str(payment.id),
                PaymentStatus.COMPLETED,
                result.get("transaction_id"),
            )

            # Record transaction
            await trans_repo.create(
                payment_id=str(payment.id),
                status="completed",
                amount=payment.amount,
                transaction_id=result.get("transaction_id"),
                message="Payment processed successfully",
            )

            await session.commit()
            await publisher.publish_payment_processed(payment)

        else:
            # Update payment as failed
            error_msg = result.get("error", "Unknown payment error")
            payment = await repo.set_error(str(payment.id), error_msg)

            # Record failed transaction
            await trans_repo.create(
                payment_id=str(payment.id),
                status="failed",
                amount=payment.amount,
                message=error_msg,
            )

            await session.commit()
            await publisher.publish_payment_failed(payment)

            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg,
            )

        return PaymentResponse.from_orm(payment)

    except Exception as e:
        await session.rollback()
        logger.error(f"Payment processing error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Payment processing failed",
        )


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: str,
    session: AsyncSession = Depends(get_session),
) -> PaymentResponse:
    """
    Get payment by ID.

    Args:
        payment_id: Payment ID
        session: Database session

    Returns:
        PaymentResponse with payment details
    """
    repo = PaymentRepository(session)
    payment = await repo.get_by_id(payment_id)

    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )

    return PaymentResponse.from_orm(payment)


@router.post("/{payment_id}/refund", response_model=PaymentResponse)
async def refund_payment(
    payment_id: str,
    refund_request: PaymentRefundRequest,
    session: AsyncSession = Depends(get_session),
    publisher: PaymentEventPublisher = Depends(get_event_publisher),
) -> PaymentResponse:
    """
    Refund a payment.

    Args:
        payment_id: Payment ID to refund
        refund_request: Refund details
        session: Database session
        publisher: Event publisher

    Returns:
        PaymentResponse with updated payment details
    """
    repo = PaymentRepository(session)
    trans_repo = TransactionRepository(session)

    payment = await repo.get_by_id(payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")

    if payment.status != PaymentStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail="Only completed payments can be refunded",
        )

    try:
        # Process refund with Stripe
        result = await stripe.refund_payment(
            transaction_id=payment.transaction_id,
            amount=refund_request.amount or payment.amount,
        )

        if result.get("success"):
            # Update payment status
            payment = await repo.update_status(str(payment.id), PaymentStatus.REFUNDED)

            # Record refund transaction
            await trans_repo.create(
                payment_id=str(payment.id),
                status="refunded",
                amount=refund_request.amount or payment.amount,
                transaction_id=result.get("refund_id"),
                message=f"Refund processed: {refund_request.reason}",
            )

            await session.commit()

        else:
            raise HTTPException(
                status_code=400,
                detail=result.get("error", "Refund processing failed"),
            )

        return PaymentResponse.from_orm(payment)

    except Exception as e:
        await session.rollback()
        logger.error(f"Refund processing error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Refund processing failed",
        )
