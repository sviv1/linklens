import { useState } from "react";
import { api } from "../api.js";
import CopyButton from "./CopyButton.jsx";

const EXPIRY_OPTIONS = [
  { value: "", label: "Never expires" },
  { value: "1", label: "Expires in 1 day" },
  { value: "7", label: "Expires in 7 days" },
  { value: "30", label: "Expires in 30 days" },
  { value: "365", label: "Expires in 1 year" },
];

export default function ShortenForm({ onCreated }) {
  const [url, setUrl] = useState("");
  const [alias, setAlias] = useState("");
  const [expires, setExpires] = useState("");
  const [showOptions, setShowOptions] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [created, setCreated] = useState(null);

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setCreated(null);
    setBusy(true);
    try {
      const body = { url: url.trim() };
      if (alias.trim()) body.alias = alias.trim();
      if (expires) body.expires_in_days = Number(expires);
      const link = await api.createLink(body);
      setCreated(link);
      setUrl("");
      setAlias("");
      onCreated(link);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="shorten" onSubmit={submit} noValidate>
      <div className="shorten-row">
        <label className="visually-hidden" htmlFor="long-url">Long link</label>
        <input
          id="long-url"
          className="shorten-input"
          type="url"
          inputMode="url"
          placeholder="Paste a long link, e.g. https://example.com/a-very-long-article"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          required
        />
        <button className="btn btn-primary" type="submit" disabled={busy || !url.trim()}>
          {busy ? "Shortening…" : "Shorten link"}
        </button>
      </div>

      <button
        type="button"
        className="link-button"
        aria-expanded={showOptions}
        onClick={() => setShowOptions((v) => !v)}
      >
        {showOptions ? "Hide options" : "Custom alias or expiry"}
      </button>

      {showOptions && (
        <div className="shorten-options">
          <div className="field">
            <label htmlFor="alias">Custom alias</label>
            <input
              id="alias"
              type="text"
              placeholder="kafka-failures"
              value={alias}
              onChange={(e) => setAlias(e.target.value)}
              aria-describedby="alias-hint"
            />
            <p id="alias-hint" className="hint">4–32 characters. Include a dash or underscore.</p>
          </div>
          <div className="field">
            <label htmlFor="expiry">Expiry</label>
            <select id="expiry" value={expires} onChange={(e) => setExpires(e.target.value)}>
              {EXPIRY_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </div>
        </div>
      )}

      {error && <p className="message message-error" role="alert">{error}</p>}

      {created && (
        <div className="created" role="status">
          <span className="created-label">Short link ready</span>
          <a className="created-url" href={created.short_url} target="_blank" rel="noreferrer">
            {created.short_url}
          </a>
          <CopyButton text={created.short_url} />
        </div>
      )}
    </form>
  );
}
