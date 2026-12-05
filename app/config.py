from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_LLM_BASE_URL = "https://api.openai.com/v1"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://linklens:linklens@localhost:5432/linklens"
    readonly_database_url: str = "postgresql+asyncpg://linklens_ro:linklens_ro@localhost:5432/linklens"
    readonly_password: str = "linklens_ro"
    redis_url: str = "redis://localhost:6379/0"
    base_url: str = "http://localhost:8000"

    # Short codes are base62(id + offset) so even the first links get 3+ characters.
    code_offset: int = 100_000
    cache_ttl_seconds: int = 3600
    create_rate_limit_per_minute: int = 30
    ai_rate_limit_per_minute: int = 10
    # Set true only when the API sits behind a proxy you control (e.g. the web UI's nginx),
    # which overwrites X-Real-IP with the real client address.
    trust_proxy_headers: bool = False

    # Any OpenAI-compatible API works (OpenAI, Ollama, vLLM, ...).
    llm_base_url: str = DEFAULT_LLM_BASE_URL
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    embed_model: str = "text-embedding-3-small"
    embed_dim: int = 1536
    # Local models on a laptop CPU can take well over 30 s to summarise a page.
    llm_timeout_seconds: float = 120

    safe_browsing_api_key: str = ""
    blocked_domains: str = ""  # comma-separated, e.g. "evil.com,phish.net"
    max_fetch_bytes: int = 2_000_000
    # Extra root certificates to trust, e.g. a corporate proxy's root CA (see certs/README.md).
    extra_ca_dir: str = "/certs"

    @property
    def llm_enabled(self) -> bool:
        # Hosted providers need a key; a custom base URL (e.g. local Ollama) may not.
        return bool(self.llm_api_key) or self.llm_base_url != DEFAULT_LLM_BASE_URL

    @property
    def blocked_domain_set(self) -> set[str]:
        return {d.strip().lower() for d in self.blocked_domains.split(",") if d.strip()}


settings = Settings()
