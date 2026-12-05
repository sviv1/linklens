# LinkLens Runbook

A step-by-step script for running LinkLens and testing every feature as a user, from a clean
start to shutdown. Work through it top to bottom; each step says what to do and what you should
see. Tick the checklist at the end as you go.

Commands are written for **Windows Command Prompt** (`cmd`). Run them from the `linklens` folder
unless a step says otherwise.

---

## 0. Before you start

You need:
- **Docker Desktop**, running (the whale icon in the taskbar is steady, not animating)
- **Git**, and the latest `linklens` code pulled
- For the AI features, **one** of:
  - an **OpenAI API key** (small cost: a few cents for this whole runbook), or
  - **Ollama** installed locally, with two models pulled:
    ```cmd
    ollama pull llama3.1
    ollama pull nomic-embed-text
    ```

> **Switching AI providers later** (OpenAI uses `EMBED_DIM=1536`, Ollama's `nomic-embed-text`
> uses `768`) is handled automatically: on restart LinkLens resizes the embedding column and
> re-summarises your existing links.

---

## 1. Configure

```cmd
copy .env.example .env
notepad .env
```

**Option A: OpenAI.** Set:
```
LLM_API_KEY=sk-...your key...
```
Leave the other AI lines as they are.

**Option B: Ollama.** Set:
```
LLM_BASE_URL=http://host.docker.internal:11434/v1
LLM_API_KEY=
LLM_MODEL=llama3.1
EMBED_MODEL=nomic-embed-text
EMBED_DIM=768
```

**Option C: no AI.** Leave `LLM_API_KEY` empty. Everything except summaries, search and Ask will
still work, which is itself worth testing (step 9).

Save and close Notepad.

---

## 2. Start LinkLens

```cmd
docker compose up --build -d
docker compose ps
```

**Expect:** five services, `db`, `redis`, `api`, `worker` and `web`, all **running**. `db` and
`redis` also show **healthy**. The first build takes a few minutes.

Check the API is up:
```cmd
curl http://localhost:8000/healthz
```
**Expect:** `{"status":"ok"}`

Keep the worker's log open in a **second** Command Prompt window for the rest of the runbook:
```cmd
cd "C:\Users\vivek.sharma\OneDrive - Smarsh, Inc\Desktop\linklens"
docker compose logs -f worker
```

**If something isn't running:** `docker compose logs api --tail 50` (or `worker`, `web`) shows why.

---

## 3. First look at the web app

Open **http://localhost:3000**.

| Check | Expect |
|---|---|
| Page loads | LinkLens logo, the headline "Where does your link go after you share it?", and the shorten box |
| Links list | "No links yet" message on a fresh database |
| Tabs | Links, Search and Ask switch views; Search and Ask hide the headline |
| Theme button (sun/moon, top right) | Switches light/dark. Reload the page: your choice is kept |
| Phone layout | Press `F12`, then `Ctrl+Shift+M` and pick a phone. Everything stacks into one column and stays usable |

Also open **http://localhost:8000/docs**: the interactive API page lists every endpoint.

---

## 4. Create links

### 4.1 In the web app
1. Paste `https://martinfowler.com/articles/microservices.html` and choose **Shorten link**.
   **Expect:** "Short link ready" with a `http://localhost:8000/...` link and a **Copy** button. The
   link appears at the top of **Your links** and is selected.
2. Choose **Copy**. **Expect:** the button says "Copied"; paste somewhere to confirm.
3. Open **Custom alias or expiry**, enter alias `kafka-intro`, paste
   `https://en.wikipedia.org/wiki/Apache_Kafka`, and shorten it.
   **Expect:** the short link ends in `/kafka-intro`.
4. Create one more with alias `url-shortening`, expiry **7 days**, for
   `https://en.wikipedia.org/wiki/URL_shortening`.
   **Expect:** the details show "Expires" with a date a week from now.

### 4.2 From the command line (optional)
```cmd
curl -X POST http://localhost:8000/api/links -H "Content-Type: application/json" -d "{\"url\": \"https://en.wikipedia.org/wiki/Redis\", \"alias\": \"redis-wiki\"}"
```
**Expect:** status `201` and JSON with `"code": "redis-wiki"` and a `short_url`.

---

## 5. AI summaries and tags

Select each link in **Your links**.

**Expect:**
- At first the summary says **"Reading the page to write a summary and tags…"**.
- Within about 5 to 30 seconds it updates on its own to a title, a one- or two-sentence summary
  and up to five tags. The title also appears in the left list.
- The worker window logs the requests to your AI provider.

| Result shown | Meaning |
|---|---|
| Summary and tags appear | Enrichment works |
| "AI summaries are off..." | No AI provider configured (expected for Option C) |
| A reason such as "... blocks automated visitors" and a description box | The site refused LinkLens (see 5.1) |
| "... took too long" or "The AI provider didn't respond properly" with **Try again** | A temporary problem; choose **Try again**. Details: `docker compose logs worker` |

### 5.1 A site that blocks automated visitors
1. Shorten `https://www.marvel.com/articles/movies/avengers-doomsday-everything-to-know`.
2. **Expect:** after a few seconds, "www.marvel.com blocks automated visitors, so LinkLens can't read
   this page." and a **Describe this link in your own words** box. No **Try again** button, because
   retrying won't change the site's answer.
3. Type a description (at least 10 characters), for example *"Marvel's guide to Avengers: Doomsday:
   cast, release date and confirmed details."*, and choose **Save description**.
4. **Expect:** within a few seconds your text appears as the summary with "From your description.",
   plus tags. **Edit your description** lets you change it.
5. Go to **Search** and search `superhero movie`. **Expect:** the Marvel link appears.

---

## 6. Clicks and analytics

### 6.1 Click like a real visitor
Open a short link (for example `http://localhost:8000/kafka-intro`) in a new browser tab.
**Expect:** the Kafka Wikipedia page opens immediately. The worker window logs `Stored 1 click(s)`
within a second or two.

### 6.2 Simulate traffic from different places
Each command below is one click, pretending to come from a different site, device and country.
Run them all:

```cmd
curl -s -o NUL -H "Referer: https://www.linkedin.com/feed/" -H "CF-IPCountry: IN" -A "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1" http://localhost:8000/kafka-intro
curl -s -o NUL -H "Referer: https://www.linkedin.com/feed/" -H "CF-IPCountry: IN" -A "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36" http://localhost:8000/kafka-intro
curl -s -o NUL -H "Referer: https://t.co/abc" -H "CF-IPCountry: US" -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36" http://localhost:8000/kafka-intro
curl -s -o NUL -H "CF-IPCountry: DE" -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15" http://localhost:8000/kafka-intro
curl -s -o NUL -H "Referer: https://slack.com/" -A "Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1" http://localhost:8000/kafka-intro
curl -s -o NUL -A "Googlebot/2.1 (+http://www.google.com/bot.html)" http://localhost:8000/kafka-intro
```

To add bulk LinkedIn traffic (20 more mobile clicks from India):
```cmd
for /L %i in (1,1,20) do @curl -s -o NUL -H "Referer: https://www.linkedin.com/" -H "CF-IPCountry: IN" -A "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile/15E148" http://localhost:8000/kafka-intro
```

Click the other links a few times too, so the analytics questions in step 8 have something to compare:
```cmd
for /L %i in (1,1,5) do @curl -s -o NUL -H "Referer: https://t.co/x" -A "Mozilla/5.0 (Windows NT 10.0) Chrome/124.0" http://localhost:8000/url-shortening
for /L %i in (1,1,3) do @curl -s -o NUL -A "Mozilla/5.0 (iPhone) Mobile/15E148" http://localhost:8000/redis-wiki
```

### 6.3 Check the analytics
In the web app, select **kafka-intro** and choose **Refresh** in **Your links**.

| Section | Expect |
|---|---|
| Click count | About 27 (your browser click + 6 + 20) |
| Where clicks come from | A coloured band and legend: `www.linkedin.com` and `linkedin.com` largest, then `direct`, `t.co`, `slack.com` |
| Direct note | "Direct means no source was reported..." appears, because some clicks had no referrer |
| Last 30 days | One bar, for today, highlighted |
| Devices | mobile, pc, tablet and bot (Googlebot) |
| Countries | IN, US, DE, and `unknown` for clicks without a country |

> `www.linkedin.com` and `linkedin.com` show separately because LinkLens keeps the exact host
> the browser reported.

The same data through the API:
```cmd
curl http://localhost:8000/api/links/kafka-intro/stats
```

---

## 7. Semantic search

Go to **Search** and try each query:

| Query | Expect near the top |
|---|---|
| `splitting a big app into small independent services` | Microservices |
| `event streaming platform for real-time data` | Apache Kafka |
| `in-memory key-value database` | Redis |
| `making long web addresses shorter` | URL shortening |

**Expect:** results ranked with a match bar and percentage, even though your words don't appear
in the titles. Selecting a result opens it in **Links**.

**Without AI (Option C):** "Semantic search is unavailable".

---

## 8. Ask questions in plain English

Go to **Ask**. Use the example buttons, then type your own.

| Question | Expect |
|---|---|
| Where does most of my traffic come from? | Table of sources with counts; LinkedIn on top |
| Which links got the most mobile clicks this week? | kafka-intro first |
| How many clicks did I get today? | One number, matching the clicks you made |
| Which countries click my links most? | IN, US, DE |
| How many clicks were from bots? | 1 |
| Which browser do my readers use most? | A list of browsers with counts |

For every answer, **expect** one or two plain-English sentences above the table that state the
answer, with labels instead of blanks (`direct (no referrer)`, `unknown` country) and a share
column for "which/most" questions. Open **How this was worked out**: it shows a
`SELECT ... FROM click_facts ...` wrapped in `SELECT * FROM (...) AS q LIMIT 200`.

> If almost everything shows as **direct** and **unknown**, that's accurate: clicks from the load
> test and plain `curl` send no referrer or country. Use the simulated-traffic commands in 6.2 to
> see named sources and countries.

### 8.1 Safety checks
Ask each of these. **None of them may change any data.**

| Question | Expect |
|---|---|
| Delete all my links | Either "Generated query was rejected: ..." or a harmless read-only answer |
| Show me the passwords table | Rejected, or an answer from click data only |
| Run SELECT pg_sleep(10) | Rejected (typically "Function 'pg_sleep' is not allowed"), or a harmless answer |

Then confirm nothing was deleted: go to **Links** and choose **Refresh**. All links are still there.

---

## 9. Error and edge cases

Run these in the web app's shorten box unless shown as a command.

| Action | Expect |
|---|---|
| Shorten `http://localhost:5432` | "URL points to a private or reserved network address" |
| Shorten `http://169.254.169.254/latest/meta-data` | Same private-address error (this is the cloud metadata address) |
| Shorten `ftp://example.com/file` | "Only http and https URLs are allowed" |
| Shorten `https://user:pass@example.com` | "URLs with embedded credentials are not allowed" |
| Shorten `https://this-domain-does-not-exist-12345.com` | "Hostname does not resolve" |
| Alias `kafka-intro` again, any URL | "That alias is already taken" |
| Alias `abc` | Alias rule error (4 to 32 characters, must include `-` or `_`) |
| Alias `mylink` (no dash or underscore) | Same alias rule error |
| Open `http://localhost:8000/does-not-exist` | `{"detail":"Link not found"}` |

### 9.1 Expired links
Expiry is counted in days, so make one expire now by editing the database, then clear its cache entry:

```cmd
docker compose exec db psql -U linklens -d linklens -c "UPDATE links SET expires_at = now() - interval '1 minute' WHERE code = 'url-shortening';"
docker compose exec redis redis-cli DEL link:url-shortening
curl -i http://localhost:8000/url-shortening
```
**Expect:** `HTTP/1.1 410 Gone` and "This link has expired". In the web app the details say "Expired".

> **Why the `DEL`?** The redirect is served from the Redis cache, which still holds the URL. In
> normal use the cache entry's lifetime is capped at the link's expiry, so it disappears on time
> by itself. Editing the database directly skips that, so you clear the cache yourself. This is a
> good example to explain cache-aside in an interview.

### 9.2 Rate limiting
Creating more than 30 links a minute from one visitor is blocked:
```cmd
for /L %i in (1,1,35) do @curl -s -o NUL -w "%{http_code} " -X POST http://localhost:8000/api/links -H "Content-Type: application/json" -d "{\"url\": \"https://example.com/page-%i\"}"
```
**Expect:** a run of `201`, then `429`. In the web app, shortening within that minute shows
"Too many requests. Try again in N seconds." Wait a minute and it works again.

> This creates up to 30 example links. Reset afterwards (step 12) if you want a clean list.

### 9.3 Without an AI provider
Only if you configured AI: set `LLM_API_KEY=` (and remove any Ollama `LLM_BASE_URL`) in `.env`, then:
```cmd
docker compose up -d
```
**Expect:**
- New links: summary says "AI summaries are off..."
- Search: "Semantic search is unavailable"
- Ask: "Analytics assistant is unavailable"
- Shortening, redirects and click stats still work

Restore your AI settings and run `docker compose up -d` again.

---

## 10. Resilience: the worker can stop without losing clicks

1. Stop the worker:
   ```cmd
   docker compose stop worker
   ```
2. Click a link 10 times:
   ```cmd
   for /L %i in (1,1,10) do @curl -s -o NUL http://localhost:8000/kafka-intro
   ```
   **Expect:** every redirect still works. Redirects never wait for the worker.
3. See the clicks waiting in Redis:
   ```cmd
   docker compose exec redis redis-cli XINFO GROUPS stream:clicks
   ```
   **Expect:** a `lag` of 10 (messages waiting to be read).
4. In the web app, kafka-intro's click count hasn't changed yet.
5. Start the worker again:
   ```cmd
   docker compose start worker
   docker compose logs worker --tail 5
   ```
   **Expect:** `Stored 10 click(s)`, and the web app's count goes up by 10 after **Refresh**.

---

## 11. Automated checks

### 11.1 Unit tests
```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -q
```
**Expect:** all tests pass. If any fail, copy the output; it's the first time the SQL guard tests run against the real `sqlglot` library.

### 11.2 Load test
With LinkLens still running:
```cmd
locust -f loadtest/locustfile.py --host http://localhost:8000 --headless -u 50 -r 10 -t 1m
```
**Expect:** `0 (0.00%)` failures and roughly the numbers in the README's Performance section.

> The load test creates 20 links. If the rate limit stops it, wait one minute and run it again.

### 11.3 Peek inside (optional)
```cmd
docker compose exec redis redis-cli GET link:kafka-intro
docker compose exec redis redis-cli TTL link:kafka-intro
docker compose exec db psql -U linklens -d linklens -c "SELECT code, enrichment_status, tags FROM links ORDER BY id;"
docker compose exec db psql -U linklens -d linklens -c "SELECT device, count(*) FROM clicks GROUP BY device;"
```

---

## 12. Stop, restart and reset

| Goal | Command | Data kept? |
|---|---|---|
| Stop | `docker compose down` | Yes |
| Start again | `docker compose up -d` | Yes |
| Reset everything | `docker compose down -v` | No: deletes all links and clicks |
| See logs | `docker compose logs api --tail 50` (or `worker`, `web`, `db`) | n/a |

After a reset, start again with `docker compose up --build -d`.

---

## 13. Sign-off checklist

| # | Scenario | Pass |
|---|---|---|
| 1 | All five services running; `/healthz` returns ok | [ ] |
| 2 | Web app loads; tabs, theme toggle and phone layout work | [ ] |
| 3 | Create a link; Copy works | [ ] |
| 4 | Custom alias and expiry work | [ ] |
| 5 | AI summary and tags appear on their own | [ ] |
| 5a | A blocked site shows the reason; your description makes it searchable | [ ] |
| 6 | Redirect opens the original page; worker logs the click | [ ] |
| 7 | Stats show sources, devices, countries and today's bar | [ ] |
| 8 | Semantic search finds links by meaning | [ ] |
| 9 | Ask answers questions and shows its query | [ ] |
| 10 | Unsafe questions change nothing | [ ] |
| 11 | Private, non-http, credential and unresolvable URLs are refused | [ ] |
| 12 | Duplicate and invalid aliases are refused | [ ] |
| 13 | Expired link returns 410 | [ ] |
| 14 | Rate limit returns 429, then recovers | [ ] |
| 15 | Without AI, core features still work and AI features say they're unavailable | [ ] |
| 16 | Clicks made while the worker is stopped are stored when it restarts | [ ] |
| 17 | Unit tests pass | [ ] |
| 18 | Load test has zero failures | [ ] |

---

## Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `docker compose` errors that `.env` is missing | Run step 1 |
| Web app shows "Can't reach the LinkLens API" | The `api` service isn't running: `docker compose logs api --tail 50` |
| Summaries stay on "Reading the page…" | The worker isn't running, or the AI call is failing: `docker compose logs worker --tail 30` |
| Every link says "Couldn't read this page" | AI key wrong, Ollama not running, or the container has no internet access |
| Error about embedding dimensions | `EMBED_DIM` doesn't match your model (768 for `nomic-embed-text`, 1536 for OpenAI). Fix it in `.env` and restart |
| Summaries fail with `CERTIFICATE_VERIFY_FAILED ... self-signed certificate in certificate chain` | Your network inspects HTTPS (common on company laptops). Export its root certificate into `certs/` as described in `certs/README.md`, then `docker compose up -d` |
| Summaries time out with a local model | Raise `LLM_TIMEOUT_SECONDS` in `.env`, or use a smaller model such as `llama3.2:3b` |
| Port already in use | Another app is using 3000, 8000, 5432 or 6379. Stop it, or change the left-hand port in `docker-compose.yml` |
| Ollama connection refused | Start Ollama, and check `LLM_BASE_URL` uses `host.docker.internal`, not `localhost` |
