"""Background worker: consumes click and enrichment streams with Redis consumer groups."""

import asyncio
import logging
import socket
from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx
import redis.asyncio as redis
from sqlalchemy import select
from user_agents import parse as parse_user_agent

from app import enrichment, events
from app.cache import client as redis_client
from app.config import settings
from app.db import SessionLocal
from app.models import Click, Link

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("linklens.worker")

GROUP = "linklens-workers"
CONSUMER = socket.gethostname()


def _device(ua_string: str) -> tuple[str, str]:
    ua = parse_user_agent(ua_string or "")
    if ua.is_bot:
        device = "bot"
    elif ua.is_tablet:
        device = "tablet"
    elif ua.is_mobile:
        device = "mobile"
    elif ua.is_pc:
        device = "pc"
    else:
        device = "other"
    return device, (ua.browser.family or "Other")[:64]


def _referrer_domain(referrer: str) -> str | None:
    host = urlsplit(referrer).hostname if referrer else None
    return host.lower()[:255] if host else None


def _country(value: str) -> str | None:
    value = (value or "").strip().upper()
    return value if len(value) == 2 and value.isalpha() and value != "XX" else None


async def handle_clicks(messages: list[dict]) -> None:
    codes = {m.get("code") for m in messages if m.get("code")}
    async with SessionLocal() as session:
        rows = await session.execute(select(Link.code, Link.id).where(Link.code.in_(codes)))
        ids = dict(rows.all())
        clicks = []
        for m in messages:
            link_id = ids.get(m.get("code"))
            if link_id is None:
                continue
            try:
                clicked_at = datetime.fromtimestamp(float(m["ts"]), tz=timezone.utc)
                device, browser = _device(m.get("user_agent", ""))
            except (KeyError, ValueError):
                # Skip malformed events instead of blocking the stream with a message that can never succeed.
                log.warning("Dropping malformed click event: %s", m)
                continue
            clicks.append(
                Click(
                    link_id=link_id,
                    clicked_at=clicked_at,
                    referrer_domain=_referrer_domain(m.get("referrer", "")),
                    device=device,
                    browser=browser,
                    country=_country(m.get("country", "")),
                )
            )
        session.add_all(clicks)
        await session.commit()
    log.info("Stored %d click(s)", len(clicks))


async def handle_enrichment(messages: list[dict], http: httpx.AsyncClient) -> None:
    for m in messages:
        async with SessionLocal() as session:
            link = await session.get(Link, int(m["link_id"]))
            if link is None or link.enrichment_status == "done":
                continue
            if not settings.llm_enabled:
                link.enrichment_status = "skipped"
            else:
                try:
                    await enrichment.enrich_link(http, link)
                except Exception:
                    log.exception("Enrichment failed for link %s", link.id)
                    link.enrichment_status = "failed"
            await session.commit()


async def consume(stream: str, handler, batch_size: int) -> None:
    try:
        await redis_client.xgroup_create(stream, GROUP, id="0", mkstream=True)
    except redis.ResponseError as exc:
        if "BUSYGROUP" not in str(exc):
            raise

    # First drain messages this consumer read but never acknowledged (e.g. after a crash), then new ones.
    last_id = "0"
    while True:
        try:
            resp = await redis_client.xreadgroup(GROUP, CONSUMER, {stream: last_id}, count=batch_size, block=5000)
            entries = resp[0][1] if resp else []
            if last_id == "0" and not entries:
                last_id = ">"
                continue
            if not entries:
                continue
            await handler([fields for _, fields in entries])
            await redis_client.xack(stream, GROUP, *[msg_id for msg_id, _ in entries])
        except Exception:
            # Unacknowledged messages stay pending and are retried on the next pass.
            log.exception("Error while consuming %s; retrying", stream)
            last_id = "0"
            await asyncio.sleep(2)


async def main() -> None:
    async with httpx.AsyncClient() as http:
        await asyncio.gather(
            consume(events.CLICK_STREAM, handle_clicks, batch_size=200),
            consume(events.ENRICH_STREAM, lambda msgs: handle_enrichment(msgs, http), batch_size=5),
        )


if __name__ == "__main__":
    asyncio.run(main())
