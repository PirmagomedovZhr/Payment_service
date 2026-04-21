import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import router
from app.broker import broker
from app.workers.outbox_worker import poll_outbox

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await broker.start()
    logger.info("RabbitMQ broker started")

    outbox_task = asyncio.create_task(poll_outbox())
    logger.info("Outbox worker started")

    yield

    outbox_task.cancel()
    try:
        await outbox_task
    except asyncio.CancelledError:
        pass
    await broker.close()
    logger.info("Shutdown complete")


app = FastAPI(title="Payment Service", lifespan=lifespan)
app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok"}
