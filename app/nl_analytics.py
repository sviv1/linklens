"""Natural-language questions -> guarded, read-only SQL over the click_facts view."""

import httpx
from fastapi.encoders import jsonable_encoder

from app import llm
from app.db import readonly_engine
from app.sql_guard import guard_sql

SCHEMA = """
View click_facts (one row per click):
  code text             -- short code of the link
  url text              -- destination URL
  tags text[]           -- AI-generated topic tags of the link
  clicked_at timestamptz
  referrer_domain text  -- NULL means direct traffic
  device text           -- one of: mobile, tablet, pc, bot, other
  browser text
  country text          -- ISO 3166-1 alpha-2, may be NULL
""".strip()

SYSTEM_PROMPT = (
    "You translate analytics questions into a single PostgreSQL SELECT statement.\n"
    f"{SCHEMA}\n"
    "Rules: query only click_facts; read-only; no comments; use now() for relative dates.\n"
    'Respond with JSON only: {"sql": "<query>", "explanation": "<one sentence>"}'
)

STATEMENT_TIMEOUT = "3s"


async def answer(http: httpx.AsyncClient, question: str) -> dict:
    data = await llm.chat_json(http, SYSTEM_PROMPT, question)
    safe_sql = guard_sql(str(data.get("sql", "")))

    # Defense in depth: the guard above, a least-privilege role that can only read click_facts,
    # a read-only transaction, and a statement timeout.
    async with readonly_engine.connect() as conn:
        await conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        await conn.exec_driver_sql(f"SET LOCAL statement_timeout = '{STATEMENT_TIMEOUT}'")
        result = await conn.exec_driver_sql(safe_sql)
        rows = [dict(row._mapping) for row in result]
        await conn.rollback()

    return {"sql": safe_sql, "explanation": str(data.get("explanation", "")), "rows": jsonable_encoder(rows)}
