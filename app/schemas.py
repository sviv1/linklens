import re
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

# Aliases must contain '-' or '_'. Base62 codes never do, so aliases can't collide with generated codes.
ALIAS_RE = re.compile(r"^(?=.*[-_])[A-Za-z0-9_-]{4,32}$")


class LinkCreate(BaseModel):
    url: str = Field(max_length=2048)
    alias: str | None = None
    expires_in_days: int | None = Field(default=None, ge=1, le=365)

    @field_validator("alias")
    @classmethod
    def check_alias(cls, value: str | None) -> str | None:
        if value is not None and not ALIAS_RE.fullmatch(value):
            raise ValueError("alias must be 4-32 chars of letters, digits, '-' or '_', and include '-' or '_'")
        return value


class LinkOut(BaseModel):
    code: str
    short_url: str
    url: str
    created_at: datetime
    expires_at: datetime | None
    title: str | None
    summary: str | None
    tags: list[str] | None
    enrichment_status: str
    enrichment_error: str | None = None
    user_description: str | None = None


class DescriptionUpdate(BaseModel):
    description: str = Field(min_length=10, max_length=1000)


class LinkListItem(LinkOut):
    clicks: int


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
