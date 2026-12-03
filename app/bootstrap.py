"""Idempotent schema setup: extension, tables, analytics view, read-only role, vector index."""

from app import models  # noqa: F401  (registers tables on Base.metadata)
from app.config import settings
from app.db import Base, engine

VIEW_SQL = """
CREATE OR REPLACE VIEW click_facts AS
SELECT l.code, l.url, l.tags, c.clicked_at, c.referrer_domain, c.device, c.browser, c.country
FROM clicks c JOIN links l ON l.id = c.link_id
"""


def _role_sql(password: str) -> str:
    escaped = password.replace("'", "''")
    return f"""
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'linklens_ro') THEN
    CREATE ROLE linklens_ro LOGIN PASSWORD '{escaped}';
  END IF;
END
$$
"""


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
        await conn.run_sync(Base.metadata.create_all)
        await conn.exec_driver_sql(
            "CREATE INDEX IF NOT EXISTS ix_links_embedding ON links USING hnsw (embedding vector_cosine_ops)"
        )
        await conn.exec_driver_sql(VIEW_SQL)
        await conn.exec_driver_sql(_role_sql(settings.readonly_password))
        # The view runs with its owner's privileges, so the role needs SELECT on the view only.
        await conn.exec_driver_sql("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM linklens_ro")
        await conn.exec_driver_sql("GRANT USAGE ON SCHEMA public TO linklens_ro")
        await conn.exec_driver_sql("GRANT SELECT ON click_facts TO linklens_ro")
