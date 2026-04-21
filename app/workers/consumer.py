import asyncio
import logging
import random
from datetime import datetime, timezone
from uuid import UUID

from faststream import FastStream
from sqlalchemy import select

from app.broker import broker, dlq_queue, dlx_exchange, payments_exchange, payments_queue
from app.database import async_session
from app.models.payment import Payment, PaymentStatus
from app.services.webhook_service import send_webhook

logger = logging.getLogger(__name__)

app = FastStream(broker)


async def emulate_gateway() -> bool:
    delay = random.uniform(2, 5)
    await asyncio.sleep(delay)
    return random.random() < 0.9


@broker.subscriber(payments_queue, payments_exchange, retry=3)
async def process_payment(data: dict) -> None:
    payment_id = UUID(data["payment_id"])
    logger.info("Processing payment %s", payment_id)

    success = await emulate_gateway()

    async with async_session() as session:
        result = await session.execute(
            select(Payment).where(Payment.id == payment_id)
        )
        payment = result.scalar_one_or_none()
        if payment is None:
            logger.error("Payment %s not found", payment_id)
            return

        if payment.status != PaymentStatus.PENDING:
            logger.info("Payment %s already processed, skipping", payment_id)
            return

        payment.status = PaymentStatus.SUCCEEDED if success else PaymentStatus.FAILED
        payment.processed_at = datetime.now(timezone.utc)
        await session.commit()
        await session.refresh(payment)

    logger.info("Payment %s → %s", payment_id, payment.status.value)

    if payment.webhook_url:
        await send_webhook(
            payment.webhook_url,
            {
                "payment_id": str(payment.id),
                "status": payment.status.value,
                "amount": str(payment.amount),
                "currency": payment.currency.value,
                "processed_at": payment.processed_at.isoformat(),
            },
        )

    if not success:
        raise RuntimeError(f"Payment {payment_id} processing failed at gateway")


@broker.subscriber(dlq_queue, dlx_exchange)
async def handle_dlq(data: dict) -> None:
    logger.error("DLQ received message: %s", data)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(app.run())
