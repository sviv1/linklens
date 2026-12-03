import redis.asyncio as redis

from app.config import settings

client = redis.from_url(settings.redis_url, decode_responses=True)


def _key(code: str) -> str:
    return f"link:{code}"


async def get_url(code: str) -> str | None:
    return await client.get(_key(code))


async def set_url(code: str, url: str, ttl_seconds: int) -> None:
    if ttl_seconds > 0:
        await client.set(_key(code), url, ex=ttl_seconds)
