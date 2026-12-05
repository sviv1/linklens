import { useState } from "react";
import { api } from "../api.js";

export default function SearchView({ onOpen }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event) => {
    event.preventDefault();
    if (query.trim().length < 2) return;
    setBusy(true);
    setError("");
    try {
      setResults(await api.search(query.trim()));
    } catch (err) {
      setError(err.message);
      setResults(null);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="panel">
      <h2>Search by meaning</h2>
      <p className="muted lede">
        Describe what a link was about. Results match on meaning, so the exact words don't need to appear in the page.
      </p>

      <form className="inline-form" onSubmit={submit}>
        <label className="visually-hidden" htmlFor="search-q">Search your links</label>
        <input
          id="search-q"
          type="search"
          placeholder="systems that keep working when servers crash"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button className="btn btn-primary" type="submit" disabled={busy || query.trim().length < 2}>
          {busy ? "Searching…" : "Search"}
        </button>
      </form>

      {error && <p className="message message-error" role="alert">{error}</p>}

      {results && results.length === 0 && (
        <p className="muted">No matches yet. Links get searchable once their summary has been written.</p>
      )}

      {results && results.length > 0 && (
        <ol className="results">
          {results.map((r) => (
            <li key={r.code} className="result">
              <button type="button" className="result-main" onClick={() => onOpen(r.code)}>
                <span className="result-title">{r.title || r.url}</span>
                {r.summary && <span className="result-summary">{r.summary}</span>}
                <span className="result-meta">
                  <code>/{r.code}</code>
                  {r.tags && r.tags.length > 0 && <span>{r.tags.join(", ")}</span>}
                </span>
              </button>
              <span className="match" title="How closely this link matches your search">
                <span className="match-track" aria-hidden="true">
                  <span className="match-fill" style={{ width: `${Math.max(0, Math.min(1, r.similarity)) * 100}%` }} />
                </span>
                <span className="match-value">{Math.round(r.similarity * 100)}% match</span>
              </span>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
