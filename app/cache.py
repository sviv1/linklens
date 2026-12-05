import redis.asyncio as redis

from app.config import settings

# socket_timeout must be longer than the worker's 5-second blocking XREADGROUP, or an idle
# stream looks like a dead connection and raises TimeoutError.
client = redis.from_url(
    settings.redis_url,
    decode_responses=True,
    socket_timeout=30,
    socket_connect_timeout=5,
    health_check_interval=30,
)


def _key(code: str) -> str:
    return f"link:{code}"


async def get_url(code: str) -> str | None:
    return await client.get(_key(code))


async def set_url(code: str, url: str, ttl_seconds: int) -> None:
    if ttl_seconds > 0:
        await client.set(_key(code), url, ex=ttl_seconds)
