import { useEffect, useState } from "react";
import { api } from "../api.js";
import CopyButton from "./CopyButton.jsx";
import { BarList, DailyChart, SpectrumBar } from "./Charts.jsx";

const POLL_MS = 3000;
const MAX_POLLS = 20;

const ENRICHMENT_NOTES = {
  pending: "Reading the page to write a summary and tags…",
  skipped: "AI summaries are off. Add an AI provider in .env to turn them on.",
  failed: "Couldn't summarize this page.",
  blocked: "LinkLens can't read this page.",
};

function DescriptionForm({ code, initial, onSaved, onCancel }) {
  const [text, setText] = useState(initial || "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const save = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.setDescription(code, text.trim());
      onSaved();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="describe" onSubmit={save}>
      <label htmlFor={`desc-${code}`}>Describe this link in your own words</label>
      <textarea
        id={`desc-${code}`}
        rows={3}
        maxLength={1000}
        placeholder="e.g. Marvel's guide to Avengers: Doomsday: cast, release date and what's confirmed so far."
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <p className="hint">LinkLens tags it and uses it for search, so the link stays findable.</p>
      <div className="describe-actions">
        <button type="submit" className="btn btn-primary" disabled={busy || text.trim().length < 10}>
          {busy ? "Saving…" : "Save description"}
        </button>
        {onCancel && <button type="button" className="btn btn-quiet" onClick={onCancel}>Cancel</button>}
      </div>
      {error && <p className="message message-error">{error}</p>}
    </form>
  );
}

const hostOf = (url) => {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
};

const formatDate = (iso) =>
  iso ? new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }) : null;

export default function LinkDetail({ code, onChanged }) {
  const [link, setLink] = useState(null);
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);
  const [retrying, setRetrying] = useState(false);
  const [retryError, setRetryError] = useState("");
  const [editing, setEditing] = useState(false);

  const retry = async () => {
    setRetrying(true);
    setRetryError("");
    try {
      await api.retryEnrichment(code);
      setReloadKey((k) => k + 1);  // restart loading and polling
    } catch (err) {
      setRetryError(err.message);
    } finally {
      setRetrying(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    let polls = 0;
    let timer;

    const load = async () => {
      try {
        const [l, s] = await Promise.all([api.getLink(code), api.getStats(code)]);
        if (cancelled) return;
        setLink(l);
        setStats(s);
        setError("");
        // Enrichment runs in the background worker; poll until it finishes.
        if (l.enrichment_status === "pending" && polls < MAX_POLLS) {
          polls += 1;
          timer = setTimeout(load, POLL_MS);
        } else if (polls > 0) {
          onChanged();  // refresh the list so the new title shows there too
        }
      } catch (err) {
        if (!cancelled) setError(err.message);
      }
    };

    load();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [code, onChanged, reloadKey]);

  if (error) return <p className="message message-error pad">{error}</p>;
  if (!link || !stats) return <p className="muted pad">Loading…</p>;

  const expired = link.expires_at && new Date(link.expires_at) <= new Date();

  return (
    <article className="link-detail">
      <header className="detail-head">
        <h2 className="detail-title">{link.title || hostOf(link.url)}</h2>
        <a className="detail-dest" href={link.url} target="_blank" rel="noreferrer">{link.url}</a>
        <div className="detail-short">
          <a href={link.short_url} target="_blank" rel="noreferrer"><code>{link.short_url}</code></a>
          <CopyButton text={link.short_url} />
        </div>
        <p className="detail-dates muted">
          Created {formatDate(link.created_at)}
          {link.expires_at && (expired ? `. Expired ${formatDate(link.expires_at)}` : `. Expires ${formatDate(link.expires_at)}`)}
        </p>
      </header>

      <section className="detail-section">
        <h3>Summary</h3>
        {link.summary ? <p className="summary">{link.summary}</p> : !link.enrichment_error && (
          <p className={`muted ${link.enrichment_status === "pending" ? "is-pending" : ""}`}>
            {ENRICHMENT_NOTES[link.enrichment_status] || "No summary yet."}
          </p>
        )}
        {link.summary && link.user_description && link.summary === link.user_description.slice(0, 600) && (
          <p className="hint">From your description.</p>
        )}
        {link.enrichment_error && (link.enrichment_status === "failed" || link.enrichment_status === "blocked") && (
          <p className="reason">{link.enrichment_error}</p>
        )}
        {link.enrichment_status === "failed" && (
          <button type="button" className="btn btn-quiet retry" onClick={retry} disabled={retrying}>
            {retrying ? "Trying again…" : "Try again"}
          </button>
        )}
        {retryError && <p className="message message-error">{retryError}</p>}
        {(editing || ((link.enrichment_status === "failed" || link.enrichment_status === "blocked") && !link.user_description)) && (
          <DescriptionForm
            code={code}
            initial={link.user_description}
            onCancel={editing ? () => setEditing(false) : null}
            onSaved={() => {
              setEditing(false);
              setReloadKey((k) => k + 1);
            }}
          />
        )}
        {!editing && link.user_description && (
          <button type="button" className="link-button" onClick={() => setEditing(true)}>
            Edit your description
          </button>
        )}
        {link.tags && link.tags.length > 0 && (
          <ul className="tags" aria-label="Tags">
            {link.tags.map((t) => <li key={t} className="tag">{t}</li>)}
          </ul>
        )}
      </section>

      <section className="detail-section reach">
        <div className="reach-head">
          <p className="reach-total">
            <span className="reach-number">{stats.total_clicks.toLocaleString()}</span>
            <span className="reach-label">{stats.total_clicks === 1 ? "click" : "clicks"} so far</span>
          </p>
        </div>
        {stats.total_clicks > 0 ? (
          <>
            <h3>Where clicks come from</h3>
            <SpectrumBar items={stats.by_referrer} labelKey="referrer" empty="No clicks yet." />
            {stats.by_referrer.some((r) => r.referrer === "direct") && (
              <p className="hint">Direct means no source was reported: typed links, bookmarks, email and most mobile apps.</p>
            )}
          </>
        ) : (
          <p className="muted">No clicks yet. Share the short link and clicks will show up here within seconds.</p>
        )}
      </section>

      <div className="detail-grid">
        <section className="detail-section">
          <h3>Last 30 days</h3>
          {stats.total_clicks > 0 ? <DailyChart points={stats.daily_last_30_days} /> : <p className="muted">Nothing to chart yet.</p>}
        </section>
        <section className="detail-section">
          <h3>Devices</h3>
          <BarList items={stats.by_device} labelKey="device" empty="No clicks yet." />
        </section>
        <section className="detail-section">
          <h3>Countries</h3>
          <BarList items={stats.by_country} labelKey="country" empty="No clicks yet." />
        </section>
      </div>
    </article>
  );
}
