import { useEffect, useState } from "react";
import { api } from "../api.js";
import CopyButton from "./CopyButton.jsx";
import { BarList, DailyChart, SpectrumBar } from "./Charts.jsx";

const POLL_MS = 3000;
const MAX_POLLS = 20;

const ENRICHMENT_NOTES = {
  pending: "Reading the page to write a summary and tags…",
  skipped: "AI summaries are off. Add an AI provider in .env to turn them on.",
  failed: "Couldn't read this page. Some sites block automated visitors.",
};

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
  }, [code, onChanged]);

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
        {link.summary ? <p className="summary">{link.summary}</p> : (
          <p className={`muted ${link.enrichment_status === "pending" ? "is-pending" : ""}`}>
            {ENRICHMENT_NOTES[link.enrichment_status] || "No summary yet."}
          </p>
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
