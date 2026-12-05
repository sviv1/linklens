from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.config import settings
from app.db import Base


class Link(Base):
    __tablename__ = "links"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    # Nullable only between the INSERT (which assigns the id) and code assignment.
    code: Mapped[str | None] = mapped_column(String(32), unique=True, index=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # AI enrichment, filled asynchronously by the worker
    title: Mapped[str | None] = mapped_column(Text)
    summary: Mapped[str | None] = mapped_column(Text)
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String(64)))
    # pending | done | failed (worth retrying) | blocked (the page can't be read) | skipped (AI off)
    enrichment_status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    enrichment_error: Mapped[str | None] = mapped_column(Text)   # plain-language reason, shown in the UI
    user_description: Mapped[str | None] = mapped_column(Text)   # the owner's own note about the link
    embedding = mapped_column(Vector(settings.embed_dim), nullable=True)


class Click(Base):
    __tablename__ = "clicks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    link_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("links.id", ondelete="CASCADE"), nullable=False)
    clicked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    referrer_domain: Mapped[str | None] = mapped_column(String(255))
    device: Mapped[str] = mapped_column(String(16), nullable=False)
    browser: Mapped[str] = mapped_column(String(64), nullable=False)
    country: Mapped[str | None] = mapped_column(String(2))

    __table_args__ = (Index("ix_clicks_link_time", "link_id", "clicked_at"),)
