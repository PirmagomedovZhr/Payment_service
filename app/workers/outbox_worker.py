import asyncio
import json
import logging
from datetime import datetime, timezone

from sqlalchemy import select, text

from app.broker import broker, payments_exchange, payments_queue
from app.config import settings
from app.database import async_session
from app.models.outbox import OutboxEvent, OutboxStatus

logger = logging.getLogger(__name__)


async def poll_outbox() -> None:
    while True:
        try:
            async with async_session() as session:
                result = await session.execute(
                    select(OutboxEvent)
                    .where(OutboxEvent.status == OutboxStatus.PENDING)
                    .order_by(OutboxEvent.created_at)
                    .with_for_update(skip_locked=True)
                    .limit(10)
                )
                events = result.scalars().all()

                for event in events:
                    try:
                        await broker.publish(
                            message=event.payload,
                            queue=payments_queue,
                            exchange=payments_exchange,
                        )
                        event.status = OutboxStatus.SENT
                        event.processed_at = datetime.now(timezone.utc)
                        logger.info(
                            "Published outbox event %s for payment %s",
                            event.id,
                            event.payment_id,
                        )
                    except Exception:
                        event.retry_count += 1
                        if event.retry_count >= 5:
                            event.status = OutboxStatus.FAILED
                        logger.exception(
                            "Failed to publish outbox event %s", event.id
                        )

                await session.commit()
        except Exception:
            logger.exception("Outbox worker error")

        await asyncio.sleep(settings.OUTBOX_POLL_INTERVAL)
