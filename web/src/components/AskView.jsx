import { useState } from "react";
import { api } from "../api.js";

const SUGGESTIONS = [
  "Where does most of my traffic come from?",
  "Which links got the most mobile clicks this week?",
  "How many clicks did I get each day this week?",
  "Which countries click my links most?",
];

const formatCell = (value) => {
  if (value === null || value === undefined) return "—";
  if (Array.isArray(value)) return value.join(", ");
  if (typeof value === "number") return value.toLocaleString();
  if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}T/.test(value)) {
    return new Date(value).toLocaleString();
  }
  return String(value);
};

const prettyHeader = (key) => key.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());

export default function AskView() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState(null);
  const [asked, setAsked] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const ask = async (q) => {
    const text = q.trim();
    if (text.length < 3) return;
    setBusy(true);
    setError("");
    setAnswer(null);
    setAsked(text);
    try {
      setAnswer(await api.ask(text));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const columns = answer && answer.rows.length > 0 ? Object.keys(answer.rows[0]) : [];

  return (
    <div className="panel">
      <h2>Ask about your clicks</h2>
      <p className="muted lede">
        Ask in plain English. Answers come from your click data: when, where from, which device, which country, and link tags.
      </p>

      <form
        className="inline-form"
        onSubmit={(e) => {
          e.preventDefault();
          ask(question);
        }}
      >
        <label className="visually-hidden" htmlFor="ask-q">Your question</label>
        <input
          id="ask-q"
          type="text"
          placeholder="Which links got the most clicks from LinkedIn this month?"
          value={question}
          maxLength={500}
          onChange={(e) => setQuestion(e.target.value)}
        />
        <button className="btn btn-primary" type="submit" disabled={busy || question.trim().length < 3}>
          {busy ? "Working it out…" : "Ask"}
        </button>
      </form>

      <div className="suggestions" aria-label="Example questions">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            type="button"
            className="chip"
            onClick={() => {
              setQuestion(s);
              ask(s);
            }}
            disabled={busy}
          >
            {s}
          </button>
        ))}
      </div>

      {error && <p className="message message-error" role="alert">{error}</p>}

      {answer && (
        <section className="answer" aria-live="polite">
          <p className="answer-q">{asked}</p>
          {answer.explanation && <p className="answer-explanation">{answer.explanation}</p>}

          {answer.rows.length === 0 ? (
            <p className="muted">No clicks match that question yet.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    {columns.map((c) => (
                      <th key={c} scope="col" className={typeof answer.rows[0][c] === "number" ? "num" : ""}>
                        {prettyHeader(c)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {answer.rows.map((row, i) => (
                    <tr key={i}>
                      {columns.map((c) => (
                        <td key={c} className={typeof row[c] === "number" ? "num" : ""}>{formatCell(row[c])}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <details className="sql">
            <summary>See the query LinkLens ran</summary>
            <pre><code>{answer.sql}</code></pre>
          </details>
        </section>
      )}
    </div>
  );
}
