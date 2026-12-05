// Small, dependency-free charts for click analytics.

// Spectrum colours for traffic sources, in order of share.
const SPECTRUM = ["var(--s1)", "var(--s2)", "var(--s3)", "var(--s4)", "var(--s5)", "var(--s6)"];

export function SpectrumBar({ items, labelKey, empty }) {
  if (!items || items.length === 0) return <p className="muted">{empty}</p>;
  const total = items.reduce((sum, i) => sum + i.clicks, 0);
  return (
    <div className="spectrum">
      <div className="spectrum-band" role="img" aria-label={items.map((i) => `${i[labelKey]} ${i.clicks}`).join(", ")}>
        {items.map((item, idx) => (
          <span
            key={item[labelKey]}
            className="spectrum-segment"
            style={{ flexGrow: item.clicks, background: SPECTRUM[idx % SPECTRUM.length] }}
            title={`${item[labelKey]}: ${item.clicks.toLocaleString()} clicks`}
          />
        ))}
      </div>
      <ul className="spectrum-legend">
        {items.map((item, idx) => (
          <li key={item[labelKey]}>
            <span className="swatch" style={{ background: SPECTRUM[idx % SPECTRUM.length] }} aria-hidden="true" />
            <span className="legend-label">{item[labelKey]}</span>
            <span className="legend-value">{item.clicks.toLocaleString()}</span>
            <span className="legend-share">{total ? Math.round((item.clicks / total) * 100) : 0}%</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function BarList({ items, labelKey, empty }) {
  if (!items || items.length === 0) return <p className="muted">{empty}</p>;
  const max = Math.max(...items.map((i) => i.clicks));
  const total = items.reduce((sum, i) => sum + i.clicks, 0);
  return (
    <ul className="barlist">
      {items.map((item) => {
        const label = item[labelKey];
        const share = total ? Math.round((item.clicks / total) * 100) : 0;
        return (
          <li key={label} className="barlist-row">
            <span className="barlist-label" title={label}>{label}</span>
            <span className="barlist-track" aria-hidden="true">
              <span className="barlist-fill" style={{ width: `${(item.clicks / max) * 100}%` }} />
            </span>
            <span className="barlist-value">
              {item.clicks.toLocaleString()} <span className="muted">({share}%)</span>
            </span>
          </li>
        );
      })}
    </ul>
  );
}

function lastNDays(n) {
  const days = [];
  const today = new Date();
  today.setUTCHours(0, 0, 0, 0);
  for (let i = n - 1; i >= 0; i -= 1) {
    const d = new Date(today);
    d.setUTCDate(today.getUTCDate() - i);
    days.push(d.toISOString().slice(0, 10));
  }
  return days;
}

const shortDate = (iso) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString(undefined, { month: "short", day: "numeric", timeZone: "UTC" });

export function DailyChart({ points }) {
  // The API only returns days that had clicks; fill in the gaps so the chart shows 30 days.
  const counts = new Map((points || []).map((p) => [String(p.day).slice(0, 10), p.clicks]));
  const days = lastNDays(30);
  const values = days.map((d) => counts.get(d) || 0);
  const max = Math.max(1, ...values);
  const width = 300;
  const height = 72;
  const gap = 2;
  const barWidth = width / days.length - gap;
  const total = values.reduce((a, b) => a + b, 0);

  return (
    <figure className="daily">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        preserveAspectRatio="none"
        role="img"
        aria-label={`${total} clicks over the last 30 days`}
      >
        {values.map((v, i) => {
          const h = v === 0 ? 1 : Math.max(3, (v / max) * (height - 4));
          return (
            <rect
              key={days[i]}
              x={i * (barWidth + gap)}
              y={height - h}
              width={barWidth}
              height={h}
              rx="1"
              className={`daily-bar${v === 0 ? " is-empty" : ""}${i === days.length - 1 ? " is-today" : ""}`}
            >
              <title>{`${shortDate(days[i])}: ${v} click${v === 1 ? "" : "s"}`}</title>
            </rect>
          );
        })}
      </svg>
      <figcaption className="daily-axis">
        <span>{shortDate(days[0])}</span>
        <span>Today</span>
      </figcaption>
    </figure>
  );
}
