# LinkLens — AI-Powered Link Intelligence Platform

LinkLens is a URL shortener that also tells you who clicked, reads the pages you save,
lets you find links by meaning, and answers questions about your traffic in plain English.

- **Short links** you can share anywhere, with optional custom aliases and expiry dates
- **Click analytics**: where readers came from, what device they used, which country, and when
- **AI summaries and tags** for every link you save
- **Semantic search**: find links by what they're about, not by exact words
- **Plain-English analytics**: ask "Which links got the most mobile clicks this week?" and get an answer

LinkLens comes with a web app at `http://localhost:3000` and a REST API with interactive docs
at `http://localhost:8000/docs`.

---

## Contents

- [A typical week with LinkLens](#a-typical-week-with-linklens)
- [Features](#features)
- [Using the web app](#using-the-web-app)
- [Where AI is used](#where-ai-is-used)
- [Asking questions in plain English](#asking-questions-in-plain-english)
- [Getting started](#getting-started)
- [Runbook: test every feature step by step](RUNBOOK.md)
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
- **Countries**, from the `CF-IPCountry` header Cloudflare adds. Running locally, without
  Cloudflare in front, countries show as **unknown**
- **Daily clicks** for the last 30 days

**What "referrer" means.** When someone clicks a link on a website, their browser usually tells
the next site which page they came from (the HTTP `Referer` header). LinkLens keeps just the site
name. Clicks with no referrer are shown as **direct**: typed or pasted links, bookmarks, email
clients, most mobile and desktop apps (WhatsApp, Slack, Teams), and scripts such as `curl`.
Browsers also drop the referrer when going from an `https://` page to an `http://` link, so while
LinkLens runs on `http://localhost`, even clicks from LinkedIn arrive as direct. On a real
`https://` domain, clicks from websites show their source.

LinkLens does not store names, email addresses or IP addresses of people who click.

### AI summaries and tags
Shortly after you save a link, LinkLens visits the page in the background and adds:
- the page **title**
- a one- or two-sentence **summary**
- up to five **topic tags**

You see these whenever you look up the link, so you know what it is without opening it.

**When a page can't be read.** Some sites block automated visitors (many big brand, news and
shopping sites do), and some links aren't web pages at all (PDFs, videos). LinkLens then shows the
reason in plain language, for example *"www.marvel.com blocks automated visitors"*, and offers a
box to **describe the link in your own words**. Your description becomes the summary, gets tagged,
and makes the link searchable. Temporary problems such as timeouts get a **Try again** button and
are retried automatically when the worker restarts; permanent ones (blocked, missing pages) aren't
retried, because the site has already said no. LinkLens doesn't disguise itself as a browser to get
around a site's bot protection.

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

## Using the web app

Open **http://localhost:3000** after starting LinkLens.

![Links view: a link's summary, tags, 30-day click chart, and where clicks come from](docs/screenshots/ui-links.png)
*Shown with sample data.*

**Shorten a link.** Paste a long link into the box at the top and choose **Shorten link**.
Open **Custom alias or expiry** to pick your own alias or set an expiry date. The new short
link appears with a **Copy** button and is selected in your links list.

**Links.** The left column lists your links, newest first, with their click counts. Select one
to see:
- its title, destination and short link
- the AI summary and tags (the page shows "Reading the page…" until they're ready, and updates
  on its own). If the page can't be read, you see why, and a box to **describe the link in your
  own words**; temporary problems also get a **Try again** button
- total clicks and a 30-day chart
- where clicks come from, devices, and countries

**Search.** Describe what a link was about, for example *"systems that keep working when servers
crash"*. Results are ranked by how closely they match, and selecting one opens it in Links.

**Ask.** Type a question about your clicks, or pick one of the example questions. You get a
plain-English answer, a table of results, and **How this was worked out** underneath, with the
query LinkLens ran.

![Ask view: a plain-English question answered as a table, with the generated query](docs/screenshots/ui-ask.png)

The web app starts in your system's light or dark setting. Use the sun/moon button in the top
right to switch; your choice is remembered in this browser. It also works on phones.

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

Send a question to `POST /api/analytics/ask`. LinkLens returns a one- or two-sentence answer in
plain English, the result table, and how it was worked out (a short explanation plus the exact
query), so you can check it. Missing values are labelled: clicks without a referrer show as
**direct**, and clicks without a country as **unknown**. "Which" and "most" questions return a
ranked breakdown with each row's share, not just the top row.

### What it knows about
Your questions are answered from your **click records**. Each click has:

| Field | Meaning |
|---|---|
| `link`, `url` | The short code and destination of the clicked link |
| `tags` | The link's AI-generated topic tags |
| `clicked_at` | When the click happened |
| `source` | The site the click came from, or `direct` when none was reported |
| `device` | mobile, tablet, pc, bot or other |
| `browser` | e.g. Chrome, Safari |
| `country` | Two-letter country code, or `unknown` |

These come from a database view, `click_facts`, which fills in `direct` and `unknown` itself, so
the AI never has to remember to label missing values.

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
SELECT source, COUNT(*) AS clicks,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_percent
FROM click_facts
GROUP BY source
ORDER BY clicks DESC
LIMIT 10
```

### What it can't answer
- **Page content.** "Which articles are about Kafka?" isn't answerable from click data; use
  **semantic search** for that. Tags *are* available, so "clicks on Kafka-tagged links" works.
- **Links with no clicks.** Answers come from click records, so a link nobody has clicked
  doesn't appear.
- **Who clicked.** No personal details are stored.
- **Changes.** It can only read. "Delete my old links" or "reset my stats" is refused.
- **Very large or slow queries.** Answers are capped at 200 rows and must finish within 3 seconds.

AI-generated queries can occasionally misread a question. If a generated query fails, LinkLens
shows the model the database's error once so it can correct itself; if it still fails, you're asked
to rephrase. Because every answer includes the query it ran, you can always check it.

---

## Getting started

### Requirements
- Docker Desktop
- An API key for an OpenAI-compatible provider, or a local [Ollama](https://ollama.com) install
  (optional; only needed for the AI features)

### Run it
On a company network that inspects HTTPS (for example with Netskope or Zscaler), first put your
network's root certificate in `certs/`, as described in [`certs/README.md`](certs/README.md).
Otherwise AI summaries fail with a certificate error.

```bash
cp .env.example .env          # Windows: copy .env.example .env
# edit .env: add LLM_API_KEY, or point LLM_BASE_URL at Ollama (see comments in the file)
docker compose up --build
```
Then open:
- **http://localhost:3000**: the web app
- **http://localhost:8000/docs**: interactive API docs. Each endpoint has a **Try it out** button.

### Working on the web app
To change the UI with instant reload, keep the backend running in Docker and start Vite:
```bash
cd web
npm install
npm run dev        # http://localhost:5173, forwards /api to http://localhost:8000
```

To test every feature end to end, follow the **[runbook](RUNBOOK.md)**.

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
| `EMBED_MODEL` / `EMBED_DIM` | `text-embedding-3-small` / `1536` | Embedding model and its vector size. Changing it later is handled on restart: the column is resized and existing links are re-summarised |
| `LLM_TIMEOUT_SECONDS` | `120` | How long to wait for each AI call |
| `SAFE_BROWSING_API_KEY` | empty | Enables Google Safe Browsing checks |
| `BLOCKED_DOMAINS` | empty | Comma-separated domains to refuse |
| `CREATE_RATE_LIMIT_PER_MINUTE` | `30` | Link creations per visitor per minute |
| `AI_RATE_LIMIT_PER_MINUTE` | `10` | Searches and questions per visitor per minute |
| `EXTRA_CA_DIR` | `/certs` | Extra root certificates to trust (mounted from `./certs`), for networks with a TLS-inspecting proxy |
| `TRUST_PROXY_HEADERS` | `false` (`true` in Docker Compose) | Read the visitor's IP from `X-Real-IP` set by the web app's nginx |

---

## API reference

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/links` | Create a short link. Body: `url`, optional `alias`, optional `expires_in_days` |
| `GET` | `/api/links?limit=50&offset=0` | Your links, newest first, each with its click count |
| `GET` | `/{code}` | Redirect to the original URL (302); `410` if expired |
| `GET` | `/api/links/{code}` | Link details, including AI title, summary, tags and enrichment status |
| `GET` | `/api/links/{code}/stats` | Click analytics |
| `POST` | `/api/links/{code}/enrich` | Try the AI summary again |
| `PUT` | `/api/links/{code}/description` | Save your own description. Body: `description` (10–1000 characters) |
| `GET` | `/api/search?q=...&limit=10` | Semantic search over saved links |
| `POST` | `/api/analytics/ask` | Plain-English analytics. Body: `question` |
| `GET` | `/healthz` | Health check |

Common responses: `201` created · `409` alias taken · `410` link expired · `422` invalid or
unsafe URL · `429` rate limit exceeded (see the `Retry-After` header) · `503` AI feature unavailable.

---

## How it works

```
Browser ──▶ web (nginx :3000) ── /api ──▶ API (FastAPI :8000) ──▶ PostgreSQL + pgvector
   │                                         │   ▲
   │                                         │   └── cache-aside ──┐
   └──── GET /{code} ──────────────────────▶ API ── 302             ▼
                                             │                    Redis
                                             └── XADD ──▶ stream:clicks / stream:enrich
                                                                    │
                                    Worker (consumer groups) ◀──────┘
                                      ├──▶ PostgreSQL (clicks, summaries, embeddings)
                                      ├──▶ target web pages (safe fetch)
                                      └──▶ AI provider (OpenAI or Ollama)
```

Three parts:
- **API** (`app/`): handles every request and stays fast by doing only quick work: cache lookups,
  small queries, and appending events to a Redis Stream.
- **Worker** (`app/worker.py`, same codebase): does the slow work in the background: storing clicks
  in batches, fetching pages, and calling the AI provider.
- **Web app** (`web/`): a React single-page app built with Vite and served by nginx, which also
  forwards `/api` calls to the API so the browser only talks to one origin. Charts are plain SVG,
  with no chart library, and the fonts (Bitter, DM Sans, Anonymous Pro, all under the SIL Open Font
  License) are bundled in `web/public/fonts`, so the app works without calling a font CDN.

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
| **Fixed-window rate limiting, proxy headers trusted only when configured** | One Redis round trip per request. Client-supplied headers are ignored by default because they're spoofable; with `TRUST_PROXY_HEADERS=true` the API reads `X-Real-IP`, which the web app's nginx overwrites, so each visitor gets their own limit instead of sharing the proxy's. |
| **nginx proxies `/api`** | The browser sees one origin, so no CORS configuration is needed. |
| **Failures classified as permanent or temporary** | A 403 or 404 won't fix itself, so those links are marked `blocked` and not retried; timeouts and server errors are `failed` and retried. Each gets a plain-language reason in the UI. |
| **No browser disguise** | The fetcher identifies itself as a bot with a contact URL. Sites that block bots are respected; the owner can describe the link instead. |
| **Link-preview metadata first** | `og:title` / `og:description` are read before body text, so pages built mostly by JavaScript still get a useful summary. |
| **Pre-labelled analytics view** | `click_facts` exposes `source` and `country` with `direct` / `unknown` already filled in, so smaller models write simpler, correct SQL. |
| **One self-correction attempt** | If a generated query fails in the database, the model sees the error and retries once. Guard rejections are never retried. |
| **Plain-English answer from the rows** | A second AI call explains the actual result in a sentence; if it fails, the table is still shown. |
| **Trust extra CAs instead of disabling TLS checks** | On networks with HTTPS inspection, the network's root certificate is added to the trusted set; verification stays on. |
| **Self-healing schema** | Startup adds new columns and resizes the embedding column when `EMBED_DIM` changes, queuing affected links for re-summarising. |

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
Unit tests cover base62 codes, URL safety (including private and IPv4-mapped addresses), the
SQL guard, and how page-fetch failures are classified.
CI runs the test suite on every push (GitHub Actions).

---

## Known limitations

- **Heavy load:** at 200 concurrent users on one laptop, a single API process with an uncapped Redis
  connection pool returned errors. Planned fixes: a bounded connection pool, multiple workers, and
  falling back to Postgres if Redis fails.
- **DNS rebinding:** the fetcher validates DNS before connecting but doesn't pin the resolved IP, so a
  hostile DNS server could still race it.
- **Fixed-window rate limiting** allows a burst at window boundaries; a sliding window or token bucket
  would smooth it.
- **Proxy header trust:** Docker Compose sets `TRUST_PROXY_HEADERS=true` for the web app's nginx. The API's
  port 8000 is also published for redirects, so a caller hitting it directly could set `X-Real-IP` to dodge
  rate limits. In production, expose only the proxy.
- **Country analytics** relies on the `CF-IPCountry` header, so it is only populated behind Cloudflare.
  A GeoIP lookup would work without it once the app is public.
- **Referrers locally:** on `http://localhost`, browsers send no referrer from `https://` sites, so
  most clicks show as direct until LinkLens runs on an `https://` domain.
- **Bot-protected sites** can't be summarised automatically; the owner's description is used instead.
- **Small local models** occasionally misread analytics questions; the self-correction step and the
  visible query help, and a larger model helps more.
- **Sequential codes are guessable.** Fine for a shortener, but a keyed permutation would hide link volume.

## History

The original Flask version (redirects, click analytics, media uploads) is preserved on the
`legacy-flask` branch.
