import { useReducedMotion } from "framer-motion";
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router";
import { api, apiJson } from "../api";
import { BackendNotice, useAuth } from "../auth";
import { useSite } from "../data";

type Box = { x: number; y: number; w: number; h: number };
type Fix = { id: string; title: string; detail: string; css: string; tailwind: string };
type Issue = {
  id: string;
  type: string;
  severity: string;
  summary: string;
  detail: string;
  box: Box | null;
  fixes: Fix[];
};
type AuditPayload = {
  id?: string | null;
  task_id?: string;
  score: number;
  has_image?: boolean;
  result: {
    badge: "Measured" | "Estimated";
    note: string;
    score: number;
    issues: Issue[];
    verified?: string | null;
    summary: { issues: number; by_type: Record<string, number> };
  };
};

const SAMPLES = [
  "pricing-low_contrast-easy-mobile-0001",
  "pricing-misalignment-easy-desktop-0001",
  "pricing-small_tap_target-easy-desktop-0001",
];
const STEPS = ["Uploading", "Rendering", "Measuring", "Checking", "Suggesting"];

function ScoreRing({ score }: { score: number }) {
  const length = 2 * Math.PI * 26;
  return (
    <svg className="mini-ring" viewBox="0 0 64 64" aria-hidden="true">
      <circle cx="32" cy="32" r="26" className="ring-track" />
      <circle
        cx="32"
        cy="32"
        r="26"
        className="ring-value"
        style={{ strokeDasharray: length, strokeDashoffset: length * (1 - score / 100) }}
      />
    </svg>
  );
}

export function AuditRoute() {
  const { user } = useAuth();
  const data = useSite();
  const reduced = useReducedMotion();
  const [tab, setTab] = useState<"upload" | "url" | "html">("upload");
  const [file, setFile] = useState<File | null>(null);
  const [url, setUrl] = useState("");
  const [htmlFile, setHtmlFile] = useState<File | null>(null);
  const [apiKey, setApiKey] = useState("");
  const [viewport, setViewport] = useState<"desktop" | "mobile">("desktop");
  const [step, setStep] = useState(-1);
  const [error, setError] = useState("");
  const [audit, setAudit] = useState<AuditPayload | null>(null);
  const [shown, setShown] = useState(0);
  const [score, setScore] = useState(0);
  const [open, setOpen] = useState<string | null>(null);
  const [zoom, setZoom] = useState(1);
  const [copied, setCopied] = useState("");
  const [preview, setPreview] = useState("");
  const [slider, setSlider] = useState(50);

  useEffect(() => {
    function onPaste(event: ClipboardEvent) {
      const image = [...(event.clipboardData?.files || [])].find((item) => item.type.startsWith("image/"));
      if (image) {
        setTab("upload");
        setFile(image);
      }
    }
    window.addEventListener("paste", onPaste);
    return () => window.removeEventListener("paste", onPaste);
  }, []);

  useEffect(() => {
    if (!audit) return;
    if (reduced) {
      setShown(audit.result.issues.length);
      setScore(audit.score);
      return;
    }
    setShown(0);
    setScore(0);
    const boxes = window.setInterval(() => {
      setShown((current) => {
        if (!audit || current >= audit.result.issues.length) {
          window.clearInterval(boxes);
          return current;
        }
        return current + 1;
      });
    }, 280);
    const target = audit.score;
    const counter = window.setInterval(() => {
      setScore((current) => {
        if (current >= target) {
          window.clearInterval(counter);
          return target;
        }
        return Math.min(target, current + 4);
      });
    }, 30);
    return () => {
      window.clearInterval(boxes);
      window.clearInterval(counter);
    };
  }, [audit, reduced]);

  const imageUrl = useMemo(() => {
    if (!audit) return "";
    if (audit.task_id) return `/screens/${audit.task_id}.png`;
    if (audit.id) return `/api/audit/${audit.id}/image`;
    return "";
  }, [audit]);

  async function run(work: () => Promise<AuditPayload>) {
    setError("");
    setAudit(null);
    setPreview("");
    setStep(0);
    const timer = window.setInterval(() => setStep((current) => Math.min(STEPS.length - 1, current + 1)), reduced ? 0 : 700);
    try {
      const next = await work();
      setAudit(next);
      setStep(-1);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The audit failed.");
      setStep(-1);
    } finally {
      window.clearInterval(timer);
    }
  }

  async function runSample(id: string) {
    await run(() => apiJson<AuditPayload>("/api/audit/sample", { method: "POST", body: JSON.stringify({ id }) }));
  }

  async function runUpload() {
    if (!user) {
      setError("Sign in to audit your own screenshot. You can still run one sample.");
      return;
    }
    if (!file) {
      setError("Choose a PNG, JPG, or WebP image.");
      return;
    }
    if (!apiKey.trim()) {
      setError("Add a Gemini API key for this request. It is not stored.");
      return;
    }
    const body = new FormData();
    body.append("upload", file);
    await run(async () => {
      const response = await api("/api/audit/screenshot", { method: "POST", body, headers: { "X-Gemini-Key": apiKey.trim() } });
      const payload = (await response.json()) as AuditPayload & { detail?: string };
      if (!response.ok) throw new Error(payload.detail || "The screenshot audit failed.");
      return payload;
    });
  }

  async function runUrl() {
    if (!user) {
      setError("URL checks need an account.");
      return;
    }
    await run(() => apiJson<AuditPayload>("/api/audit/url", { method: "POST", body: JSON.stringify({ url, viewport }) }));
  }

  async function runHtml() {
    if (!user) {
      setError("HTML checks need an account.");
      return;
    }
    if (!htmlFile) {
      setError("Choose an HTML file.");
      return;
    }
    const body = new FormData();
    body.append("upload", htmlFile);
    body.append("viewport", viewport);
    await run(async () => {
      const response = await api("/api/audit/html", { method: "POST", body });
      const payload = (await response.json()) as AuditPayload & { detail?: string };
      if (!response.ok) throw new Error(payload.detail || "The HTML audit failed.");
      return payload;
    });
  }

  async function applyFix(issue: Issue, fix: Fix) {
    if (!audit?.id) {
      setPreview("Preview only");
      setCopied(fix.css);
      return;
    }
    const response = await apiJson<{ label: string; audit: AuditPayload }>("/api/audit/fix", {
      method: "POST",
      body: JSON.stringify({ id: audit.id, issue_id: issue.id, option_id: fix.id }),
    });
    setPreview(response.label);
    setAudit(response.audit);
    await navigator.clipboard.writeText(fix.css).catch(() => undefined);
    setCopied(fix.id);
  }

  const task = audit?.task_id ? data.tasks.find((item) => item.id === audit.task_id) : undefined;
  const issues = audit?.result.issues ?? [];

  return (
    <section className="audit-screen">
      <header className="audit-top">
        <div>
          <h1>Audit my screen</h1>
          <BackendNotice />
          <p className="lede">URL and HTML results are measured. Screenshot results are estimates.</p>
        </div>
        {audit ? (
          <div className="audit-score">
            <ScoreRing score={score} />
            <div>
              <strong>{score}</strong>
              <span className={`badge ${audit.result.badge === "Measured" ? "is-measured" : "is-estimated"}`}>{audit.result.badge}</span>
            </div>
          </div>
        ) : null}
      </header>
      <div className="tabs" role="tablist" aria-label="Audit input">
        {(
          [
            ["upload", "Upload screenshot"],
            ["url", "Paste URL"],
            ["html", "Upload HTML"],
          ] as const
        ).map(([id, label]) => (
          <button key={id} type="button" role="tab" aria-selected={tab === id} onClick={() => setTab(id)}>
            {label}
          </button>
        ))}
      </div>
      {tab === "upload" ? (
        <div
          className="drop"
          onDragOver={(event) => event.preventDefault()}
          onDrop={(event) => {
            event.preventDefault();
            const next = event.dataTransfer.files[0];
            if (next) setFile(next);
          }}
        >
          <label>
            Screenshot
            <input
              type="file"
              accept="image/png,image/jpeg,image/webp"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            />
          </label>
          <p>{file ? file.name : "Drop, paste, or choose a PNG, JPG, or WebP up to 8MB."}</p>
          <label>
            Gemini API key
            <input type="password" autoComplete="off" value={apiKey} onChange={(event) => setApiKey(event.target.value)} />
          </label>
          <p className="hint">Used for this request only. It is not stored. Screenshot results stay estimates.</p>
          <button type="button" className="button button-solid" onClick={() => void runUpload()} disabled={step >= 0}>
            {user ? "Audit screenshot" : "Sign in to audit a screenshot"}
          </button>
        </div>
      ) : null}
      {tab === "url" ? (
        <form
          className="audit-form"
          onSubmit={(event) => {
            event.preventDefault();
            void runUrl();
          }}
        >
          <label>
            Page URL
            <input type="url" value={url} onChange={(event) => setUrl(event.target.value)} placeholder="https://example.com" required />
          </label>
          <p className="hint">Measured with a sandboxed browser. Private addresses are blocked. This needs an account.</p>
          <button className="button button-solid" type="submit" disabled={step >= 0}>
            {user ? "Measure URL" : "Sign in to measure a URL"}
          </button>
        </form>
      ) : null}
      {tab === "html" ? (
        <div className="audit-form">
          <label>
            HTML file
            <input type="file" accept="text/html,.html" onChange={(event) => setHtmlFile(event.target.files?.[0] ?? null)} />
          </label>
          <p className="hint">Rendered with network requests blocked. This needs an account.</p>
          <button type="button" className="button button-solid" onClick={() => void runHtml()} disabled={step >= 0}>
            {user ? "Measure HTML" : "Sign in to measure HTML"}
          </button>
        </div>
      ) : null}
      <div className="view-switch" role="group" aria-label="Viewport">
        <button type="button" className="button" aria-pressed={viewport === "desktop"} onClick={() => setViewport("desktop")}>
          Desktop
        </button>
        <button type="button" className="button" aria-pressed={viewport === "mobile"} onClick={() => setViewport("mobile")}>
          Mobile
        </button>
        <button type="button" className="button" onClick={() => setZoom((value) => Math.min(2.4, value + 0.2))}>
          Zoom in
        </button>
        <button type="button" className="button" onClick={() => setZoom((value) => Math.max(1, value - 0.2))}>
          Zoom out
        </button>
      </div>
      {step >= 0 ? (
        <ol className="stepper">
          {STEPS.map((label, index) => (
            <li key={label} className={index <= step ? "on" : ""}>
              {label}
            </li>
          ))}
        </ol>
      ) : null}
      <p className="auth-live" role="alert" aria-live="assertive">
        {error}
      </p>
      {!audit && step < 0 ? (
        <div className="sample-row">
          <h2>Try a measured sample</h2>
          <p>One sample runs without an account. Saving, reports, and URL mode need a login.</p>
          <div className="sample-grid">
            {SAMPLES.map((id) => (
              <button key={id} type="button" className="glass sample-card" onClick={() => void runSample(id)}>
                <img src={`/screens/${id}.png`} alt="" />
                <span>{data.tasks.find((item) => item.id === id)?.flaw_type.replaceAll("_", " ") || "Sample"}</span>
              </button>
            ))}
          </div>
          {!user ? (
            <p>
              <Link to="/login?next=%2Faudit">Log in</Link> to save an audit.
            </p>
          ) : null}
        </div>
      ) : null}
      {audit ? (
        <div className={`audit-body ${viewport}`}>
          <div className="audit-shot">
            <div className="audit-zoom" style={{ transform: `scale(${zoom})` }}>
              {imageUrl ? <img src={imageUrl} alt="Audited screen" /> : null}
              {preview && audit.id ? (
                <img className="after" src={`/api/audit/${audit.id}/after`} alt="" style={{ opacity: slider / 100 }} />
              ) : null}
              {(task?.box
                ? [
                    {
                      id: "sample-box",
                      box: {
                        x: task.box.x / task.width,
                        y: task.box.y / task.height,
                        w: task.box.width / task.width,
                        h: task.box.height / task.height,
                      },
                    },
                  ]
                : issues.slice(0, shown).map((issue, index) => ({ id: issue.id, box: issue.box, n: index + 1 }))
              ).map((mark, index) =>
                mark.box ? (
                  <span key={mark.id} className="flaw-box" style={{ left: `${mark.box.x * 100}%`, top: `${mark.box.y * 100}%`, width: `${mark.box.w * 100}%`, height: `${mark.box.h * 100}%` }}>
                    {"n" in mark ? mark.n : index + 1}
                  </span>
                ) : null,
              )}
            </div>
            {preview ? (
              <label className="slider-label">
                {preview}
                <input type="range" min={0} max={100} value={slider} onChange={(event) => setSlider(Number(event.target.value))} aria-valuetext={preview} />
              </label>
            ) : null}
          </div>
          <div className="audit-list">
            <p>{audit.result.note}</p>
            {issues.length === 0 ? <p>No flaws found.</p> : null}
            <ol>
              {issues.slice(0, shown).map((issue, index) => (
                <li key={issue.id} className="glass issue">
                  <button type="button" className="issue-toggle" aria-expanded={open === issue.id} onClick={() => setOpen(open === issue.id ? null : issue.id)}>
                    <span className="issue-num">{index + 1}</span>
                    <span>
                      <strong>{issue.summary}</strong>
                      <span className={`chip chip-${issue.severity}`}>{issue.severity}</span>
                    </span>
                  </button>
                  {open === issue.id ? (
                    <div className="issue-body">
                      <p>{issue.detail}</p>
                      {issue.fixes.slice(0, 3).map((fix) => (
                        <article key={fix.id}>
                          <h3>{fix.title}</h3>
                          <p>{fix.detail}</p>
                          {fix.css ? <pre>{fix.css}</pre> : null}
                          {fix.tailwind ? <pre>{fix.tailwind}</pre> : null}
                          <button type="button" className="button" onClick={() => void applyFix(issue, fix)}>
                            {copied === fix.id ? "Copied" : "Copy fix"}
                          </button>
                        </article>
                      ))}
                    </div>
                  ) : null}
                </li>
              ))}
            </ol>
            {audit.id ? (
              <p className="audit-downloads">
                <a href={`/api/audit/${audit.id}/report?format=md`}>Download report (Markdown)</a>
                <a href={`/api/audit/${audit.id}/report?format=pdf`}>Download report (PDF)</a>
                <a href={`/api/audit/${audit.id}/fixed`}>Download fixed HTML</a>
              </p>
            ) : (
              <p>Sign in to save this audit and download a report.</p>
            )}
          </div>
        </div>
      ) : null}
    </section>
  );
}
