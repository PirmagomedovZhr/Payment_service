import logging

import httpx

logger = logging.getLogger(__name__)

RETRY_DELAYS = [2, 4, 8]


async def send_webhook(url: str, payload: dict) -> bool:
    async with httpx.AsyncClient(timeout=10) as client:
        for attempt, delay in enumerate(RETRY_DELAYS, start=1):
            try:
                response = await client.post(url, json=payload)
                if response.status_code < 400:
                    logger.info("Webhook delivered to %s", url)
                    return True
                logger.warning(
                    "Webhook attempt %d got status %d",
                    attempt,
                    response.status_code,
                )
            except httpx.HTTPError as exc:
                logger.warning("Webhook attempt %d failed: %s", attempt, exc)

            if attempt < len(RETRY_DELAYS):
                import asyncio

                await asyncio.sleep(delay)

    logger.error("Webhook delivery to %s failed after %d attempts", url, len(RETRY_DELAYS))
    return False
