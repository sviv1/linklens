import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";
import ShortenForm from "./components/ShortenForm.jsx";
import LinksView from "./components/LinksView.jsx";
import SearchView from "./components/SearchView.jsx";
import AskView from "./components/AskView.jsx";
import ThemeToggle from "./components/ThemeToggle.jsx";

const TABS = [
  { id: "links", label: "Links" },
  { id: "search", label: "Search" },
  { id: "ask", label: "Ask" },
];

function BrandMark() {
  // A lens splitting one beam into a spectrum: one link, many sources.
  return (
    <svg className="brand-mark" viewBox="0 0 32 32" aria-hidden="true">
      <line x1="1" y1="16" x2="11" y2="16" className="beam" />
      <circle cx="15" cy="16" r="6.5" className="lens" />
      <line x1="19" y1="14" x2="31" y2="7" className="ray ray-1" />
      <line x1="20" y1="16" x2="31" y2="16" className="ray ray-2" />
      <line x1="19" y1="18" x2="31" y2="25" className="ray ray-3" />
    </svg>
  );
}

export default function App() {
  const [tab, setTab] = useState("links");
  const [links, setLinks] = useState([]);
  const [linksError, setLinksError] = useState("");
  const [loadingLinks, setLoadingLinks] = useState(true);
  const [selectedCode, setSelectedCode] = useState(null);

  const refreshLinks = useCallback(async () => {
    try {
      const data = await api.listLinks();
      setLinks(data);
      setLinksError("");
      return data;
    } catch (err) {
      setLinksError(err.message);
      return null;
    } finally {
      setLoadingLinks(false);
    }
  }, []);

  useEffect(() => {
    refreshLinks().then((data) => {
      if (data && data.length) setSelectedCode((current) => current || data[0].code);
    });
  }, [refreshLinks]);

  const handleCreated = async (link) => {
    await refreshLinks();
    setSelectedCode(link.code);
    setTab("links");
  };

  const openLink = (code) => {
    setSelectedCode(code);
    setTab("links");
  };

  return (
    <div className="app">
      <header className="masthead">
        <div className="masthead-inner">
          <div className="brand">
            <BrandMark />
            <span className="brand-name">LinkLens</span>
          </div>
          <div className="masthead-actions">
          <nav className="tabs" aria-label="Sections">
            {TABS.map((t) => (
              <button
                key={t.id}
                type="button"
                className={`tab ${tab === t.id ? "is-active" : ""}`}
                aria-current={tab === t.id ? "page" : undefined}
                onClick={() => setTab(t.id)}
              >
                {t.label}
              </button>
            ))}
          </nav>
          <ThemeToggle />
          </div>
        </div>
      </header>

      {tab === "links" && (
      <section className="hero">
        <div className="hero-inner">
          <h1>Where does your link go after you share it?</h1>
          <p className="hero-sub">Shorten it here, share it anywhere, and see which channels bring readers.</p>
          <ShortenForm onCreated={handleCreated} />
        </div>
      </section>
      )}

      <main className="content">
        {tab === "links" && (
          <LinksView
            links={links}
            loading={loadingLinks}
            error={linksError}
            selectedCode={selectedCode}
            onSelect={setSelectedCode}
            onRefresh={refreshLinks}
          />
        )}
        {tab === "search" && <SearchView onOpen={openLink} />}
        {tab === "ask" && <AskView />}
      </main>
    </div>
  );
}
