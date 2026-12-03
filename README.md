# LinkLens — AI-Powered Link Intelligence Platform

LinkLens started as a Flask URL shortener and is now a FastAPI service that shortens links,
tracks clicks without slowing redirects down, and uses LLMs to summarize, tag, and semantically
search the links you save. You can also ask analytics questions in plain English.

## Features

- **Fast redirects** — base62 short codes, Redis cache-aside lookups, 302 redirects.
- **Async click analytics** — clicks go onto a Redis Stream and a worker stores them, so redirects never wait on a database write. Breakdowns by referrer, device, country, and day.
- **AI enrichment** — each new link's page is fetched safely, then summarized and tagged by an LLM and embedded for search.
- **Semantic search** — pgvector (HNSW index, cosine distance) finds links by meaning, e.g. "that article about Kafka retries".
- **Natural-language analytics** — "Which links got the most mobile clicks this week?" becomes guarded, read-only SQL.
- **Safety** — URL validation, SSRF protection, optional Google Safe Browsing, domain blocklist, per-IP rate limiting.

## Architecture

```
            ┌──────────── POST /api/links ────────────┐
Client ──▶  FastAPI ──▶ PostgreSQL + pgvector          │
  │           │  ▲                                     ▼
  │           │  └── cache-aside ── Redis ◀── XADD stream:enrich
  │           │                        │
  └── GET /{code} ── 302 ── XADD stream:clicks
                                       │
                         Worker (consumer groups) ──▶ PostgreSQL (clicks, enrichment)
                                       └──▶ LLM API (summaries, tags, embeddings)
```

## Design decisions

| Decision | Why |
|---|---|
| **302, not 301** | Browsers cache 301s, so repeat clicks would never reach the server and analytics would undercount. |
| **Base62 of `id + offset`** | Collision-free by construction, no retry loop. Custom aliases must contain `-` or `_`, which base62 never produces, so aliases can't collide with generated codes. |
| **Cache-aside with TTL capped at expiry** | Hot links skip Postgres, and a cached entry can never outlive an expiring link. |
| **Redis Streams + consumer groups** | Click writes and LLM calls are off the request path. Unacknowledged messages are retried after a worker crash, and malformed events are dropped so they can't block the stream. |
| **Click publishing never fails a redirect** | Analytics is best-effort; the redirect is the product. |
| **Manual redirect following when fetching pages** | Every hop is re-validated, so a public URL can't redirect the fetcher to an internal address such as cloud metadata at 169.254.169.254. |
| **Four layers on NL-to-SQL** | An AST guard (single SELECT, allow-listed view only, no `pg_*` or dangerous functions, row cap), a least-privilege role that can read only one view, a read-only transaction, and a 3-second statement timeout. |
| **Page content treated as untrusted** | The enrichment prompt tells the model to ignore instructions in the page, and output is length-capped and stored as plain text. |
| **Fixed-window rate limiting, `X-Forwarded-For` not trusted** | One Redis round trip per request; the header is client-controlled and spoofable. |

## Running locally

```bash
cp .env.example .env          # add LLM_API_KEY, or point LLM_BASE_URL at a local Ollama
docker compose up --build
```

API docs: http://localhost:8000/docs

```bash
# Shorten a link
curl -X POST localhost:8000/api/links -H "Content-Type: application/json" \
     -d '{"url": "https://martinfowler.com/articles/microservices.html"}'

# Follow it (returns 302)
curl -i localhost:8000/<code>

# Link details, including AI summary and tags once the worker has processed it
curl localhost:8000/api/links/<code>

# Click analytics
curl localhost:8000/api/links/<code>/stats

# Semantic search
curl "localhost:8000/api/search?q=service%20architecture"

# Ask a question
curl -X POST localhost:8000/api/analytics/ask -H "Content-Type: application/json" \
     -d '{"question": "Which links got the most clicks from mobile devices in the last 7 days?"}'
```

Without an LLM configured, shortening, redirects, and analytics still work; enrichment is marked `skipped`
and the AI endpoints return 503.

## Tests and load testing

```bash
pip install -r requirements-dev.txt
pytest -q
locust -f loadtest/locustfile.py --host http://localhost:8000 --headless -u 200 -r 50 -t 1m
```

CI runs the test suite on every push (GitHub Actions).

## Known limitations

- **DNS rebinding:** the fetcher validates DNS before connecting but doesn't pin the resolved IP, so a hostile DNS server could still race it. Pinning the IP in a custom transport would close this.
- **Fixed-window rate limiting** allows a burst at window boundaries; a sliding window or token bucket would smooth it.
- **Country analytics** relies on the `CF-IPCountry` header, so it is only populated when deployed behind Cloudflare.
- **Sequential codes are guessable.** Fine for a shortener, but a keyed permutation would hide link volume.

## History

The original Flask version (redirects, click analytics, media uploads) is preserved on the `legacy-flask` branch.
