"""Idempotent schema setup: extension, tables, analytics view, read-only role, vector index."""

import logging

from app import models  # noqa: F401  (registers tables on Base.metadata)
from app.config import settings
from app.db import Base, engine

log = logging.getLogger("linklens.bootstrap")

# Labels are filled in here, not left to the AI: a click with no referrer has source 'direct',
# and a click with no country has country 'unknown'. Fewer rules for the model means fewer bad queries.
VIEW_SQL = """
CREATE VIEW click_facts AS
SELECT l.code AS link, l.url, l.tags, c.clicked_at,
       COALESCE(c.referrer_domain, 'direct') AS source,
       c.device, c.browser,
       COALESCE(c.country, 'unknown') AS country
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


async def _match_embedding_size(conn) -> None:
    """Resize links.embedding when EMBED_DIM changes (e.g. switching OpenAI <-> Ollama).

    Embeddings from different models aren't comparable anyway, so existing ones are cleared and
    those links are queued for re-enrichment instead of the app failing on every write.
    """
    current = (await conn.exec_driver_sql(
        "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
        "WHERE attrelid = 'links'::regclass AND attname = 'embedding'"
    )).scalar()
    wanted = f"vector({int(settings.embed_dim)})"
    if current == wanted:
        return
    log.warning("Embedding column is %s but EMBED_DIM needs %s; resizing and re-queuing enrichment", current, wanted)
    await conn.exec_driver_sql("DROP INDEX IF EXISTS ix_links_embedding")
    await conn.exec_driver_sql(
        "UPDATE links SET embedding = NULL, enrichment_status = 'pending' WHERE embedding IS NOT NULL"
    )
    await conn.exec_driver_sql(f"ALTER TABLE links ALTER COLUMN embedding TYPE {wanted}")


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS vector")
        await conn.run_sync(Base.metadata.create_all)
        # create_all doesn't add columns to an existing table, so add newer ones explicitly.
        await conn.exec_driver_sql("ALTER TABLE links ADD COLUMN IF NOT EXISTS enrichment_error TEXT")
        await conn.exec_driver_sql("ALTER TABLE links ADD COLUMN IF NOT EXISTS user_description TEXT")
        await _match_embedding_size(conn)
        await conn.exec_driver_sql(
            "CREATE INDEX IF NOT EXISTS ix_links_embedding ON links USING hnsw (embedding vector_cosine_ops)"
        )
        # DROP + CREATE (not CREATE OR REPLACE) so columns can be renamed between versions.
        await conn.exec_driver_sql("DROP VIEW IF EXISTS click_facts")
        await conn.exec_driver_sql(VIEW_SQL)
        await conn.exec_driver_sql(_role_sql(settings.readonly_password))
        # The view runs with its owner's privileges, so the role needs SELECT on the view only.
        await conn.exec_driver_sql("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM linklens_ro")
        await conn.exec_driver_sql("GRANT USAGE ON SCHEMA public TO linklens_ro")
        await conn.exec_driver_sql("GRANT SELECT ON click_facts TO linklens_ro")
