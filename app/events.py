"""Redis Streams keep slow work (click writes, AI enrichment) off the request path."""

import time

from app.cache import client as redis_client

CLICK_STREAM = "stream:clicks"
ENRICH_STREAM = "stream:enrich"
STREAM_MAX_LEN = 100_000


async def publish_click(code: str, referrer: str | None, user_agent: str | None, country: str | None) -> None:
    await redis_client.xadd(
        CLICK_STREAM,
        {
            "code": code,
            "ts": str(time.time()),
            "referrer": referrer or "",
            "user_agent": user_agent or "",
            "country": country or "",
        },
        maxlen=STREAM_MAX_LEN,
        approximate=True,
    )


async def publish_enrich(link_id: int) -> None:
    await redis_client.xadd(ENRICH_STREAM, {"link_id": str(link_id)}, maxlen=STREAM_MAX_LEN, approximate=True)
