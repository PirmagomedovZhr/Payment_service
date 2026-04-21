import uuid
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.outbox import OutboxEvent, OutboxStatus
from app.models.payment import Payment, PaymentStatus
from app.schemas.payment import PaymentCreate


async def create_payment(
    db: AsyncSession,
    data: PaymentCreate,
    idempotency_key: str,
) -> Payment:
    existing = await db.execute(
        select(Payment).where(Payment.idempotency_key == idempotency_key)
    )
    existing_payment = existing.scalar_one_or_none()
    if existing_payment is not None:
        return existing_payment

    payment = Payment(
        id=uuid.uuid4(),
        amount=data.amount,
        currency=data.currency,
        description=data.description,
        metadata_=data.metadata,
        status=PaymentStatus.PENDING,
        idempotency_key=idempotency_key,
        webhook_url=data.webhook_url,
    )
    db.add(payment)
    await db.flush()

    outbox_event = OutboxEvent(
        id=uuid.uuid4(),
        payment_id=payment.id,
        event_type="payment.new",
        payload={
            "payment_id": str(payment.id),
            "amount": str(data.amount),
            "currency": data.currency.value,
            "description": data.description,
            "webhook_url": data.webhook_url,
        },
        status=OutboxStatus.PENDING,
    )
    db.add(outbox_event)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        existing = await db.execute(
            select(Payment).where(Payment.idempotency_key == idempotency_key)
        )
        existing_payment = existing.scalar_one_or_none()
        if existing_payment is not None:
            return existing_payment
        raise

    await db.refresh(payment)
    return payment


async def get_payment(db: AsyncSession, payment_id: UUID) -> Payment | None:
    result = await db.execute(
        select(Payment).where(Payment.id == payment_id)
    )
    return result.scalar_one_or_none()
