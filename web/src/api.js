// Thin wrapper around the LinkLens REST API. Every function returns parsed JSON or throws an
// Error whose message is safe to show to the user.

function describeError(status, data, retryAfter) {
  if (status === 429) {
    return `Too many requests. Try again in ${retryAfter || "a few"} seconds.`;
  }
  const detail = data && data.detail;
  if (Array.isArray(detail)) {
    // FastAPI validation errors: [{ loc: [...], msg: "..." }]
    return detail.map((d) => d.msg.replace(/^Value error, /, "")).join(". ");
  }
  if (typeof detail === "string") return detail;
  if (status >= 500) return "The server ran into a problem. Check that the API is running.";
  return `Request failed (${status}).`;
}

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(path, {
      ...options,
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    });
  } catch {
    throw new Error("Can't reach the LinkLens API. Check that it's running on port 8000.");
  }
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = null;
  }
  if (!res.ok) {
    const error = new Error(describeError(res.status, data, res.headers.get("Retry-After")));
    error.status = res.status;
    throw error;
  }
  return data;
}

export const api = {
  createLink: (body) => request("/api/links", { method: "POST", body: JSON.stringify(body) }),
  listLinks: (limit = 100) => request(`/api/links?limit=${limit}`),
  getLink: (code) => request(`/api/links/${encodeURIComponent(code)}`),
  retryEnrichment: (code) => request(`/api/links/${encodeURIComponent(code)}/enrich`, { method: "POST" }),
  setDescription: (code, description) =>
    request(`/api/links/${encodeURIComponent(code)}/description`, {
      method: "PUT",
      body: JSON.stringify({ description }),
    }),
  getStats: (code) => request(`/api/links/${encodeURIComponent(code)}/stats`),
  search: (q, limit = 10) => request(`/api/search?q=${encodeURIComponent(q)}&limit=${limit}`),
  ask: (question) =>
    request("/api/analytics/ask", { method: "POST", body: JSON.stringify({ question }) }),
};
