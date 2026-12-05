import LinkDetail from "./LinkDetail.jsx";

const hostOf = (url) => {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
};

export default function LinksView({ links, loading, error, selectedCode, onSelect, onRefresh }) {
  if (loading) return <p className="muted pad">Loading your links…</p>;

  if (error) {
    return (
      <div className="empty">
        <p className="message message-error">{error}</p>
        <button type="button" className="btn btn-quiet" onClick={onRefresh}>Try again</button>
      </div>
    );
  }

  if (links.length === 0) {
    return (
      <div className="empty">
        <h2>No links yet</h2>
        <p className="muted">Paste a long link above to create your first short link.</p>
      </div>
    );
  }

  return (
    <div className="links-layout">
      <aside className="library" aria-label="Your links">
        <div className="library-head">
          <h2>Your links</h2>
          <button type="button" className="btn btn-quiet btn-small" onClick={onRefresh}>Refresh</button>
        </div>
        <ul className="library-list">
          {links.map((link) => (
            <li key={link.code}>
              <button
                type="button"
                className={`library-item ${link.code === selectedCode ? "is-selected" : ""}`}
                aria-current={link.code === selectedCode ? "true" : undefined}
                onClick={() => onSelect(link.code)}
              >
                <span className="library-title">{link.title || hostOf(link.url)}</span>
                <span className="library-meta">
                  <code>/{link.code}</code>
                  <span>{link.clicks.toLocaleString()} {link.clicks === 1 ? "click" : "clicks"}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      </aside>

      <section className="detail" aria-live="polite">
        {selectedCode ? (
          <LinkDetail key={selectedCode} code={selectedCode} onChanged={onRefresh} />
        ) : (
          <p className="muted pad">Choose a link to see its details.</p>
        )}
      </section>
    </div>
  );
}
