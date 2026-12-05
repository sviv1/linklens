import time

from fastapi import HTTPException, Request

from app.cache import client as redis_client
from app.config import settings


def client_ip(request: Request) -> str:
    # Client-supplied headers such as X-Forwarded-For are spoofable, so they're ignored by default.
    # Behind our own nginx, which overwrites X-Real-IP, that header is the real client address;
    # without it every visitor would share the proxy's IP and one rate-limit bucket.
    if settings.trust_proxy_headers:
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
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
