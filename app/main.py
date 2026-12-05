import asyncio
import logging
import re
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, literal, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import base62, cache, events, llm, nl_analytics, rate_limit
from app.bootstrap import init_db
from app.config import settings
from app.db import get_session
from app.http_client import new_client
from app.models import Click, Link
from app.schemas import AskRequest, DescriptionUpdate, LinkCreate, LinkListItem, LinkOut
from app.sql_guard import UnsafeQueryError
from app.url_safety import UnsafeURLError, assert_resolves_public, validate_url

log = logging.getLogger("linklens")
CODE_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
SAFE_BROWSING_URL = "https://safebrowsing.googleapis.com/v4/threatMatches:find"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    app.state.http = new_client()
    yield
    await app.state.http.aclose()


app = FastAPI(title="LinkLens", version="1.0.0", lifespan=lifespan)


def _http(request: Request) -> httpx.AsyncClient:
    return request.app.state.http


def _to_out(link: Link) -> LinkOut:
    return LinkOut(
        code=link.code,
        short_url=f"{settings.base_url}/{link.code}",
        url=link.url,
        created_at=link.created_at,
        expires_at=link.expires_at,
        title=link.title,
        summary=link.summary,
        tags=link.tags,
        enrichment_status=link.enrichment_status,
        enrichment_error=link.enrichment_error,
        user_description=link.user_description,
    )


def _cache_ttl(expires_at: datetime | None) -> int:
    """Cache entries never outlive the link itself."""
    if expires_at is None:
        return settings.cache_ttl_seconds
    remaining = int((expires_at - datetime.now(timezone.utc)).total_seconds())
    return max(0, min(settings.cache_ttl_seconds, remaining))


async def _is_flagged_by_safe_browsing(http: httpx.AsyncClient, url: str) -> bool:
    if not settings.safe_browsing_api_key:
        return False
    body = {
        "client": {"clientId": "linklens", "clientVersion": "1.0"},
        "threatInfo": {
            "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }
    try:
        resp = await http.post(SAFE_BROWSING_URL, params={"key": settings.safe_browsing_api_key}, json=body, timeout=5)
        resp.raise_for_status()
        return bool(resp.json().get("matches"))
    except httpx.HTTPError:
        # Fail open so a Safe Browsing outage doesn't take link creation down; the local checks still apply.
        log.warning("Safe Browsing lookup failed; continuing with local checks only")
        return False


async def _get_link(session: AsyncSession, code: str) -> Link:
    link = (await session.execute(select(Link).where(Link.code == code))).scalar_one_or_none()
    if link is None:
        raise HTTPException(404, "Link not found")
    return link


@app.get("/healthz")
async def healthz() -> dict:
    return {"status": "ok"}


@app.post("/api/links", status_code=201, response_model=LinkOut)
async def create_link(body: LinkCreate, request: Request, session: AsyncSession = Depends(get_session)) -> LinkOut:
    await rate_limit.enforce(request, "create", settings.create_rate_limit_per_minute)
    try:
        url = validate_url(body.url, settings.blocked_domain_set)
        await asyncio.to_thread(assert_resolves_public, httpx.URL(url).host)
    except UnsafeURLError as exc:
        raise HTTPException(422, str(exc)) from exc
    if await _is_flagged_by_safe_browsing(_http(request), url):
        raise HTTPException(422, "URL is flagged as unsafe by Google Safe Browsing")

    expires_at = datetime.now(timezone.utc) + timedelta(days=body.expires_in_days) if body.expires_in_days else None
    link = Link(url=url, expires_at=expires_at, code=body.alias)
    session.add(link)
    try:
        await session.flush()  # assigns link.id
        if link.code is None:
            link.code = base62.encode(link.id + settings.code_offset)
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(409, "That alias is already taken") from exc
    await session.refresh(link)

    await cache.set_url(link.code, link.url, _cache_ttl(link.expires_at))
    await events.publish_enrich(link.id)
    return _to_out(link)


@app.get("/api/links", response_model=list[LinkListItem])
async def list_links(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> list[LinkListItem]:
    """Newest links first, each with its total click count (one grouped query, no N+1)."""
    clicks = func.count(Click.id).label("clicks")
    stmt = (
        select(Link, clicks)
        .outerjoin(Click, Click.link_id == Link.id)
        .group_by(Link.id)
        .order_by(Link.created_at.desc(), Link.id.desc())
        .limit(limit)
        .offset(offset)
    )
    rows = (await session.execute(stmt)).all()
    return [LinkListItem(**_to_out(link).model_dump(), clicks=count) for link, count in rows]


@app.get("/api/links/{code}", response_model=LinkOut)
async def get_link(code: str, session: AsyncSession = Depends(get_session)) -> LinkOut:
    return _to_out(await _get_link(session, code))


@app.post("/api/links/{code}/enrich", response_model=LinkOut)
async def retry_enrichment(code: str, request: Request, session: AsyncSession = Depends(get_session)) -> LinkOut:
    """Queue a link for another summary attempt, e.g. after a failure."""
    await rate_limit.enforce(request, "ai", settings.ai_rate_limit_per_minute)
    if not settings.llm_enabled:
        raise HTTPException(503, "AI isn't configured. Set LLM_API_KEY or LLM_BASE_URL in .env.")
    link = await _get_link(session, code)
    link.enrichment_status = "pending"
    link.enrichment_error = None
    await session.commit()
    await events.publish_enrich(link.id)
    return _to_out(link)


@app.put("/api/links/{code}/description", response_model=LinkOut)
async def set_description(
    code: str, body: DescriptionUpdate, request: Request, session: AsyncSession = Depends(get_session)
) -> LinkOut:
    """Save the owner's own description. It's used for tags and search, and becomes the summary
    when the page itself can't be read."""
    await rate_limit.enforce(request, "ai", settings.ai_rate_limit_per_minute)
    link = await _get_link(session, code)
    link.user_description = body.description.strip()
    if settings.llm_enabled:
        link.enrichment_status = "pending"
        link.enrichment_error = None
    await session.commit()
    if settings.llm_enabled:
        await events.publish_enrich(link.id)
    return _to_out(link)


@app.get("/api/links/{code}/stats")
async def link_stats(code: str, session: AsyncSession = Depends(get_session)) -> dict:
    link = await _get_link(session, code)
    total = (await session.execute(select(func.count()).where(Click.link_id == link.id))).scalar_one()

    async def breakdown(column, label: str) -> list[dict]:
        col = column.label(label)
        stmt = (
            select(col, func.count().label("clicks"))
            .where(Click.link_id == link.id)
            .group_by(col)
            .order_by(func.count().desc())
            .limit(10)
        )
        return [dict(row._mapping) for row in await session.execute(stmt)]

    day = func.date_trunc("day", Click.clicked_at).label("day")
    since = datetime.now(timezone.utc) - timedelta(days=30)
    daily_stmt = (
        select(day, func.count().label("clicks"))
        .where(Click.link_id == link.id, Click.clicked_at >= since)
        .group_by(day)
        .order_by(day)
    )
    return {
        "code": link.code,
        "total_clicks": total,
        "by_referrer": await breakdown(func.coalesce(Click.referrer_domain, literal("direct")), "referrer"),
        "by_device": await breakdown(Click.device, "device"),
        "by_country": await breakdown(func.coalesce(Click.country, literal("unknown")), "country"),
        "daily_last_30_days": [dict(row._mapping) for row in await session.execute(daily_stmt)],
    }


@app.get("/api/search")
async def semantic_search(
    request: Request,
    q: str = Query(min_length=2, max_length=300),
    limit: int = Query(default=10, ge=1, le=50),
    session: AsyncSession = Depends(get_session),
) -> list[dict]:
    await rate_limit.enforce(request, "ai", settings.ai_rate_limit_per_minute)
    try:
        query_vector = await llm.embed(_http(request), q)
    except (llm.LLMUnavailable, httpx.HTTPError) as exc:
        raise HTTPException(503, "Semantic search is unavailable") from exc

    distance = Link.embedding.cosine_distance(query_vector).label("distance")
    stmt = select(Link, distance).where(Link.embedding.is_not(None)).order_by(distance).limit(limit)
    results = []
    for link, dist in (await session.execute(stmt)).all():
        item = _to_out(link).model_dump()
        item["similarity"] = round(1 - float(dist), 4)
        results.append(item)
    return results


@app.post("/api/analytics/ask")
async def ask_analytics(body: AskRequest, request: Request) -> dict:
    await rate_limit.enforce(request, "ai", settings.ai_rate_limit_per_minute)
    try:
        return await nl_analytics.answer(_http(request), body.question)
    except UnsafeQueryError as exc:
        raise HTTPException(422, f"Generated query was rejected: {exc}") from exc
    except nl_analytics.QueryFailed as exc:
        raise HTTPException(
            422, "LinkLens couldn't turn that into a working query. Try asking it a different way."
        ) from exc
    except (llm.LLMUnavailable, httpx.HTTPError) as exc:
        raise HTTPException(503, "Analytics assistant is unavailable") from exc


# Registered last so /api, /docs and /healthz take precedence.
@app.get("/{code}")
async def redirect(code: str, request: Request, session: AsyncSession = Depends(get_session)):
    if not CODE_RE.fullmatch(code):
        raise HTTPException(404, "Link not found")

    url = await cache.get_url(code)
    if url is None:  # cache miss: read through to Postgres, then populate the cache
        link = await _get_link(session, code)
        if link.expires_at and link.expires_at <= datetime.now(timezone.utc):
            raise HTTPException(410, "This link has expired")
        url = link.url
        await cache.set_url(code, url, _cache_ttl(link.expires_at))

    try:
        await events.publish_click(
            code=code,
            referrer=request.headers.get("referer"),
            user_agent=request.headers.get("user-agent"),
            country=request.headers.get("cf-ipcountry"),  # set by Cloudflare when deployed behind it
        )
    except Exception:  # analytics must never break a redirect
        log.exception("Failed to publish click event for %s", code)

    # 302, not 301: browsers cache 301s, which would hide repeat clicks from analytics.
    return RedirectResponse(url, status_code=302)
