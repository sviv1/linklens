import time

from fastapi import HTTPException, Request

from app.cache import client as redis_client


def client_ip(request: Request) -> str:
    # X-Forwarded-For is client-controlled and spoofable, so it is deliberately not trusted here.
    # Behind a trusted reverse proxy, read the proxy-set header instead.
    return request.client.host if request.client else "unknown"


async def enforce(request: Request, bucket: str, limit_per_minute: int) -> None:
    """Fixed-window counter per client IP: one INCR + EXPIRE round trip per request."""
    now = int(time.time())
    key = f"rl:{bucket}:{client_ip(request)}:{now // 60}"
    async with redis_client.pipeline(transaction=True) as pipe:
        pipe.incr(key)
        pipe.expire(key, 61)
        count, _ = await pipe.execute()
    if count > limit_per_minute:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded",
            headers={"Retry-After": str(60 - now % 60)},
        )
