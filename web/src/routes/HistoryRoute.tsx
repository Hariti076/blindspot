import { useEffect, useMemo, useState } from "react";
import { api, apiJson } from "../api";

type AuditRow = {
  id: string;
  source_type: string;
  score: number;
  summary: { issues: number; by_type?: Record<string, number> };
  created_at: string;
  has_image: boolean;
  result: { badge: string; issues: { summary: string }[]; note: string };
};

function Ring({ score }: { score: number }) {
  const length = 2 * Math.PI * 20;
  return (
    <svg className="mini-ring" viewBox="0 0 52 52" aria-hidden="true">
      <circle cx="26" cy="26" r="20" className="ring-track" />
      <circle cx="26" cy="26" r="20" className="ring-value" style={{ strokeDasharray: length, strokeDashoffset: length * (1 - score / 100) }} />
    </svg>
  );
}

export function HistoryRoute() {
  const [rows, setRows] = useState<AuditRow[]>([]);
  const [error, setError] = useState("");
  const [source, setSource] = useState("all");
  const [from, setFrom] = useState("");
  const [open, setOpen] = useState<AuditRow | null>(null);
  const [picked, setPicked] = useState<string[]>([]);

  async function load() {
    try {
      const body = await apiJson<{ audits: AuditRow[] }>(`/api/history${source === "all" ? "" : `?source=${source}`}`);
      setRows(body.audits);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not load history.");
    }
  }

  useEffect(() => {
    void load();
  }, [source]);

  const visible = useMemo(
    () => rows.filter((row) => !from || row.created_at.slice(0, 10) >= from),
    [rows, from],
  );
  const compared = picked.map((id) => rows.find((row) => row.id === id)).filter((row): row is AuditRow => Boolean(row));

  async function remove(id: string) {
    await api(`/api/audit/${id}`, { method: "DELETE" });
    setOpen(null);
    setPicked((current) => current.filter((item) => item !== id));
    await load();
  }

  function toggle(id: string) {
    setPicked((current) => {
      if (current.includes(id)) return current.filter((item) => item !== id);
      return [...current, id].slice(-2);
    });
  }

  return (
    <section className="history-screen">
      <header className="audit-top">
        <div>
          <h1>History</h1>
          <p className="lede">Your audits only. Uploaded images are deleted after 30 days.</p>
        </div>
      </header>
      <div className="history-filters">
        <label>
          Type
          <select value={source} onChange={(event) => setSource(event.target.value)}>
            <option value="all">All</option>
            <option value="screenshot">Screenshot</option>
            <option value="url">URL</option>
            <option value="html">HTML</option>
          </select>
        </label>
        <label>
          From
          <input type="date" value={from} onChange={(event) => setFrom(event.target.value)} />
        </label>
      </div>
      <p className="auth-live" role="alert" aria-live="assertive">
        {error}
      </p>
      {visible.length === 0 ? <p>No audits yet. Run one from Audit.</p> : null}
      <div className="history-grid">
        {visible.map((row) => (
          <article key={row.id} className="glass history-card">
            <button type="button" className="history-open" onClick={() => setOpen(row)}>
              {row.has_image ? <img src={`/api/audit/${row.id}/image`} alt="" /> : <span className="history-fallback">No image</span>}
              <span className="history-meta">
                <Ring score={row.score} />
                <span>
                  <strong>{row.score}</strong>
                  <span>{row.summary.issues} issues</span>
                  <span>{row.source_type}</span>
                  <time dateTime={row.created_at}>{row.created_at.slice(0, 10)}</time>
                </span>
              </span>
            </button>
            <label className="compare-check">
              <input type="checkbox" checked={picked.includes(row.id)} onChange={() => toggle(row.id)} />
              Compare
            </label>
          </article>
        ))}
      </div>
      {compared.length === 2 ? (
        <div className="compare">
          {compared.map((row) => (
            <article key={row.id} className="glass">
              <h2>{row.score}</h2>
              <p>
                {row.source_type} · {row.created_at.slice(0, 10)} · {row.result.badge}
              </p>
              <p>{row.summary.issues} issues</p>
            </article>
          ))}
          <p className="compare-delta">
            Score change: {compared[1].score - compared[0].score >= 0 ? "+" : ""}
            {compared[1].score - compared[0].score}
          </p>
        </div>
      ) : null}
      {open ? (
        <div className="glass history-detail">
          <h2>{open.score} · {open.result.badge}</h2>
          <p>{open.result.note}</p>
          {open.result.issues.length === 0 ? <p>No flaws found.</p> : null}
          <ul>
            {open.result.issues.map((issue) => (
              <li key={issue.summary}>{issue.summary}</li>
            ))}
          </ul>
          <button type="button" className="button" onClick={() => void remove(open.id)}>
            Delete this audit
          </button>
        </div>
      ) : null}
    </section>
  );
}
