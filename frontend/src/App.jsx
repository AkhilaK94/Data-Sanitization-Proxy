import React, { useEffect, useState } from "react";

function PageButton({ n, current, onClick }) {
  return (
    <button
      className={`page-btn ${n === current ? "active" : ""}`}
      onClick={() => onClick(n)}
      disabled={n === current}
    >
      {n}
    </button>
  );
}

function Pagination({ page, totalPages, hasNext, hasPrev, onPageChange }) {
  if (totalPages <= 1) return null;

  // Build page numbers: always show first, last, and a window around current
  const pages = [];
  const window = 1; // how many pages around current to show

  for (let i = 1; i <= totalPages; i++) {
    if (
      i === 1 ||
      i === totalPages ||
      (i >= page - window && i <= page + window)
    ) {
      pages.push(i);
    }
  }

  // Insert ellipsis gaps
  const items = [];
  let prev = 0;
  for (const p of pages) {
    if (p - prev > 1) items.push("...");
    items.push(p);
    prev = p;
  }

  return (
    <nav className="pagination">
      <button
        className="page-btn nav-btn"
        disabled={!hasPrev}
        onClick={() => onPageChange(page - 1)}
      >
        &laquo; Prev
      </button>

      {items.map((item, i) =>
        item === "..." ? (
          <span key={`dot-${i}`} className="ellipsis">&hellip;</span>
        ) : (
          <PageButton key={item} n={item} current={page} onClick={onPageChange} />
        )
      )}

      <button
        className="page-btn nav-btn"
        disabled={!hasNext}
        onClick={() => onPageChange(page + 1)}
      >
        Next &raquo;
      </button>
    </nav>
  );
}

export default function App() {
  const [posts, setPosts] = useState([]);
  const [paging, setPaging] = useState({ page: 1, total_pages: 1, total: 0, has_prev: false, has_next: false });
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);

  async function fetchPage(p) {
    setLoading(true);
    try {
      const res = await fetch(`/api/posts?page=${p}`);
      const json = await res.json();
      const cacheHeader = res.headers.get("X-Cache-Status") || "";
      setStatus(cacheHeader === "HIT" ? "Cached" : cacheHeader === "MISS" ? "Live" : "");
      setPosts(json.data || []);
      setPaging(json.pagination);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchPage(paging.page);
    const interval = setInterval(() => fetchPage(paging.page), 30_000);
    return () => clearInterval(interval);
  }, [paging.page]);

  function goToPage(p) {
    fetchPage(p);
  }

  const start = (paging.page - 1) * paging.per_page + 1;
  const end = Math.min(paging.page * paging.per_page, paging.total);

  return (
    <div className="container">
      <header className="header">
        <h1>Posts Feed</h1>
        <div className="status">Data Status: {status || "Unknown"}</div>
      </header>

      <main>
        {loading && <div className="loading">Loading...</div>}
        <div className="grid">
          {posts.map((p) => (
            <article
              key={p.id}
              className={`card ${p.sentiment === "alert" ? "alert" : "stable"}`}
            >
              <h3>{p.title}</h3>
              <p>{(p.body || "").slice(0, 120)}</p>
            </article>
          ))}
        </div>
      </main>

      <footer className="pager-section">
        {paging.total > 0 && (
          <div className="page-info">
            Showing {start}–{end} of {paging.total} posts
          </div>
        )}
        <Pagination
          page={paging.page}
          totalPages={paging.total_pages}
          hasNext={paging.has_next}
          hasPrev={paging.has_prev}
          onPageChange={goToPage}
        />
      </footer>
    </div>
  );
}
