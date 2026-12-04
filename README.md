# LinkLens — AI-Powered Link Intelligence Platform

LinkLens is a URL shortener that also tells you who clicked, reads the pages you save,
lets you find links by meaning, and answers questions about your traffic in plain English.

- **Short links** you can share anywhere, with optional custom aliases and expiry dates
- **Click analytics**: where readers came from, what device they used, which country, and when
- **AI summaries and tags** for every link you save
- **Semantic search**: find links by what they're about, not by exact words
- **Plain-English analytics**: ask "Which links got the most mobile clicks this week?" and get an answer

> **Status:** the API is complete. A web dashboard is the next milestone; for now you use
> LinkLens through the interactive API page at `http://localhost:8000/docs`.

---

## Contents

- [A typical week with LinkLens](#a-typical-week-with-linklens)
- [Features](#features)
- [Where AI is used](#where-ai-is-used)
- [Asking questions in plain English](#asking-questions-in-plain-english)
- [Getting started](#getting-started)
- [API reference](#api-reference)
- [How it works](#how-it-works)
- [Design decisions](#design-decisions)
- [Performance](#performance)
- [Known limitations](#known-limitations)

---

## A typical week with LinkLens

*Priya runs a small tech blog. She has just published "How Kafka handles failures" and wants
to know which channel actually brings readers. The numbers below are an illustrative example.*

**Monday: shorten and share.** She shortens her article URL with the alias `kafka-failures`
and gets one short link, which she posts on LinkedIn, Twitter (X), her company Slack and a
WhatsApp group.

A few seconds later LinkLens has read the article in the background:

```
Title:   How Kafka Handles Failures
Summary: Explains how Kafka uses replication, consumer groups and offset
         commits to survive broker and consumer crashes.
Tags:    kafka, distributed-systems, fault-tolerance, messaging
```

**Monday to Wednesday: readers click.** Each click takes the reader straight to her blog, and
LinkLens quietly records where they came from, their device and their country.

**Thursday: she checks the stats.**

```
Total clicks: 1,240

Top referrers            Devices          Countries
  linkedin.com   610       mobile  720      IN  540
  direct         380       pc      490      US  310
  t.co           190       tablet   30      DE   95
  slack.com       60

Daily clicks: Mon 820, Tue 310, Wed 110
```

From this she learns that LinkedIn is her best channel, most readers are on phones, and
interest dropped quickly after Monday. The 380 "direct" clicks are mostly the WhatsApp group,
because mobile apps usually don't report where a click came from.

**Friday: she asks a question.** She types *"Which of my links got the most mobile clicks this
week?"* and gets a ranked list, along with the database query LinkLens used to work it out.

**A month later: she finds an old link by meaning.** She has saved 200 links and remembers
reading something about "systems that keep working when servers crash". She searches exactly
that, and her Kafka article comes up first, even though that phrase appears nowhere in it.

---

## Features

### Short links
- Paste any `http` or `https` URL and get a short code such as `q0V`.
- Choose your own alias instead (4–32 characters, must include `-` or `_`, e.g. `kafka-failures`).
- Optionally set the link to expire after 1–365 days. Expired links show a clear
  "this link has expired" response.
- Redirects are fast: hot links are served from an in-memory cache.

### Click analytics
For every link you can see:
- **Total clicks**
- **Top referrers**: the site the reader clicked from, such as `linkedin.com` or `t.co`
- **Devices**: mobile, tablet, pc or bot
- **Countries** (when deployed behind Cloudflare)
- **Daily clicks** for the last 30 days

**What "referrer" means.** When someone clicks a link on a website, their browser usually tells
the next site which page they came from (the HTTP `Referer` header). LinkLens keeps just the site
name. Clicks with no referrer are shown as **direct**: typed or pasted links, bookmarks, email
clients, and most mobile apps such as WhatsApp.

LinkLens does not store names, email addresses or IP addresses of people who click.

### AI summaries and tags
Shortly after you save a link, LinkLens visits the page in the background and adds:
- the page **title**
- a one- or two-sentence **summary**
- up to five **topic tags**

You see these whenever you look up the link, so you know what it is without opening it.

### Semantic search
Search your saved links by what they're about. *"systems that survive server crashes"* finds an
article titled "How Kafka Handles Failures", because LinkLens compares meanings rather than
matching words. Results are ranked by how close they are, with a similarity score.

### Plain-English analytics
Ask questions about your click data in everyday language. See
[Asking questions in plain English](#asking-questions-in-plain-english).

### Safety
- Only normal web addresses are accepted; links to private or internal network addresses are refused.
- Optional check against Google Safe Browsing for known malware and phishing.
- A configurable domain blocklist.
- Per-visitor rate limits on creating links and on the AI features.

---

## Where AI is used

AI appears in three separate places:

| Feature | When it runs | What it does |
|---|---|---|
| **Summaries and tags** | Once, in the background, when you save a link | Reads the page and writes a summary and tags |
| **Semantic search** | Each time you search | Turns your search words into a "meaning fingerprint" (an embedding) and finds links with similar meaning |
| **Plain-English analytics** | Each time you ask a question | Turns your question into a database query over your click data |

LinkLens works with any OpenAI-compatible AI provider, including OpenAI and free local models
through Ollama. Without an AI provider configured, shortening, redirects and click analytics
still work; links are marked `skipped` for enrichment and the AI endpoints return a clear
"unavailable" response.

---

## Asking questions in plain English

Send a question to `POST /api/analytics/ask`. LinkLens returns the answer, a one-line
explanation, and the exact query it ran, so you can check how the answer was worked out.

### What it knows about
Your questions are answered from your **click records**. Each click has:

| Field | Meaning |
|---|---|
| link code and destination URL | Which short link was clicked |
| tags | The link's AI-generated topic tags |
| time of click | When it happened |
| referrer | The site the click came from, or empty for direct |
| device | mobile, tablet, pc, bot or other |
| browser | e.g. Chrome, Safari |
| country | Two-letter country code, when available |

### Questions you can ask

| Type | Examples |
|---|---|
| Totals and rankings | "Which link has the most clicks overall?" · "Top 5 links this week" |
| Time | "How many clicks did I get yesterday?" · "Clicks per day for kafka-failures over the last two weeks" · "What hour of the day gets the most clicks?" |
| Traffic sources | "Where does most of my traffic come from?" · "How many clicks came from LinkedIn this month?" · "What share of clicks were direct?" |
| Devices and browsers | "What percentage of clicks are on mobile?" · "Which links are most popular on phones?" · "Which browser do my readers use most?" |
| Countries | "Which countries click my links most?" · "Top links in the US" |
| Topics | "How many clicks did my Kafka-tagged links get?" · "Which topic gets the most traffic?" |
| Comparisons | "Compare LinkedIn and Twitter clicks for kafka-failures" · "Did this week get more clicks than last week?" |
| Bots | "How many clicks were from bots?" · "Top links excluding bots" |

### Example

Question:
```
Where does most of my traffic come from?
```
Query LinkLens generates and runs:
```sql
SELECT COALESCE(referrer_domain, 'direct') AS source, COUNT(*) AS clicks
FROM click_facts
GROUP BY source
ORDER BY clicks DESC
```

### What it can't answer
- **Page content.** "Which articles are about Kafka?" isn't answerable from click data; use
  **semantic search** for that. Tags *are* available, so "clicks on Kafka-tagged links" works.
- **Links with no clicks.** Answers come from click records, so a link nobody has clicked
  doesn't appear.
- **Who clicked.** No personal details are stored.
- **Changes.** It can only read. "Delete my old links" or "reset my stats" is refused.
- **Very large or slow queries.** Answers are capped at 200 rows and must finish within 3 seconds.

AI-generated queries can occasionally misread a question. Because every answer includes the
query it ran, you can always check it.

---

## Getting started

### Requirements
- Docker Desktop
- An API key for an OpenAI-compatible provider, or a local [Ollama](https://ollama.com) install
  (optional; only needed for the AI features)

### Run it
```bash
cp .env.example .env          # Windows: copy .env.example .env
# edit .env: add LLM_API_KEY, or point LLM_BASE_URL at Ollama (see comments in the file)
docker compose up --build
```
Open **http://localhost:8000/docs**. Each endpoint has a **Try it out** button: fill in the
fields and click **Execute**.

### Try it with curl
```bash
# 1. Shorten a link
curl -X POST localhost:8000/api/links -H "Content-Type: application/json" \
     -d '{"url": "https://martinfowler.com/articles/microservices.html", "alias": "micro-services"}'

# 2. Follow it (returns a 302 redirect)
curl -i localhost:8000/micro-services

# 3. See the AI summary and tags (give it a few seconds after creating)
curl localhost:8000/api/links/micro-services

# 4. Click analytics
curl localhost:8000/api/links/micro-services/stats

# 5. Search by meaning
curl "localhost:8000/api/search?q=splitting%20an%20app%20into%20small%20services"

# 6. Ask a question
curl -X POST localhost:8000/api/analytics/ask -H "Content-Type: application/json" \
     -d '{"question": "Which links got the most clicks from mobile devices in the last 7 days?"}'
```

### Configuration
All settings live in `.env`:

| Variable | Default | Purpose |
|---|---|---|
| `BASE_URL` | `http://localhost:8000` | Used to build short URLs |
| `LLM_BASE_URL` | OpenAI | Any OpenAI-compatible API (e.g. Ollama at `http://host.docker.internal:11434/v1`) |
| `LLM_API_KEY` | empty | API key; can be empty for local models |
| `LLM_MODEL` | `gpt-4o-mini` | Model for summaries, tags and analytics |
| `EMBED_MODEL` / `EMBED_DIM` | `text-embedding-3-small` / `1536` | Embedding model and its vector size |
| `SAFE_BROWSING_API_KEY` | empty | Enables Google Safe Browsing checks |
| `BLOCKED_DOMAINS` | empty | Comma-separated domains to refuse |
| `CREATE_RATE_LIMIT_PER_MINUTE` | `30` | Link creations per visitor per minute |
| `AI_RATE_LIMIT_PER_MINUTE` | `10` | Searches and questions per visitor per minute |

---

## API reference

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/links` | Create a short link. Body: `url`, optional `alias`, optional `expires_in_days` |
| `GET` | `/{code}` | Redirect to the original URL (302); `410` if expired |
| `GET` | `/api/links/{code}` | Link details, including AI title, summary, tags and enrichment status |
| `GET` | `/api/links/{code}/stats` | Click analytics |
| `GET` | `/api/search?q=...&limit=10` | Semantic search over saved links |
| `POST` | `/api/analytics/ask` | Plain-English analytics. Body: `question` |
| `GET` | `/healthz` | Health check |

Common responses: `201` created · `409` alias taken · `410` link expired · `422` invalid or
unsafe URL · `429` rate limit exceeded (see the `Retry-After` header) · `503` AI feature unavailable.

---

## How it works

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

Two processes run from the same codebase:
- **API**: handles every request and stays fast by doing only quick work: cache lookups,
  small queries, and appending events to a Redis Stream.
- **Worker**: does the slow work in the background: storing clicks in batches, fetching pages,
  and calling the AI provider.

A redirect never waits for a database write or an AI call.

---

## Design decisions

| Decision | Why |
|---|---|
| **302, not 301** | Browsers cache 301s, so repeat clicks would never reach the server and analytics would undercount. |
| **Base62 of `id + offset`** | Collision-free by construction, no retry loop. Custom aliases must contain `-` or `_`, which base62 never produces, so aliases can't collide with generated codes. |
| **Cache-aside with TTL capped at expiry** | Hot links skip Postgres, and a cached entry can never outlive an expiring link. |
| **Redis Streams + consumer groups** | Click writes and LLM calls are off the request path. Unacknowledged messages are retried after a worker crash, and malformed events are dropped so they can't block the stream. |
| **Click publishing never fails a redirect** | Analytics is best-effort; the redirect is the product. |
| **Manual redirect following when fetching pages** | Every hop is re-validated, so a public URL can't redirect the fetcher to an internal address such as cloud metadata at 169.254.169.254. |
| **Four layers on plain-English analytics** | An AST guard (single SELECT, allow-listed view only, no `pg_*` or dangerous functions, row cap), a least-privilege role that can read only one view, a read-only transaction, and a 3-second statement timeout. |
| **Page content treated as untrusted** | The enrichment prompt tells the model to ignore instructions in the page, and output is length-capped and stored as plain text. |
| **Fixed-window rate limiting, `X-Forwarded-For` not trusted** | One Redis round trip per request; the header is client-controlled and spoofable. |

---

## Performance

Redirect load test with Locust, run locally in Docker on a single laptop:

| Concurrent users | Throughput | p95 latency | Errors |
|---|---|---|---|
| 50 | ~790 req/s | 46 ms | 0% |

The load generator itself was CPU-bound at 50 users, so this is a lower bound for the API.
At 200 users the single API process degraded; see [Known limitations](#known-limitations).

```bash
pip install -r requirements-dev.txt
locust -f loadtest/locustfile.py --host http://localhost:8000 --headless -u 50 -r 10 -t 1m
```

### Tests
```bash
pytest -q
```
CI runs the test suite on every push (GitHub Actions).

---

## Known limitations

- **No web dashboard yet**; use `/docs` for now.
- **Heavy load:** at 200 concurrent users on one laptop, a single API process with an uncapped Redis
  connection pool returned errors. Planned fixes: a bounded connection pool, multiple workers, and
  falling back to Postgres if Redis fails.
- **DNS rebinding:** the fetcher validates DNS before connecting but doesn't pin the resolved IP, so a
  hostile DNS server could still race it.
- **Fixed-window rate limiting** allows a burst at window boundaries; a sliding window or token bucket
  would smooth it.
- **Country analytics** relies on the `CF-IPCountry` header, so it is only populated behind Cloudflare.
- **Sequential codes are guessable.** Fine for a shortener, but a keyed permutation would hide link volume.

## History

The original Flask version (redirects, click analytics, media uploads) is preserved on the
`legacy-flask` branch.
