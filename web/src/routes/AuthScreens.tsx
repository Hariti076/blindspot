import { Eye, EyeOff } from "lucide-react";
import { useEffect, useId, useMemo, useRef, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { apiJson, readCookie } from "../api";
import { BackendNotice, useAuth } from "../auth";

function safeNext(value: string | null) {
  if (!value || !value.startsWith("/") || value.startsWith("//")) return "/";
  return value;
}

function strength(password: string) {
  let score = 0;
  if (password.length >= 8) score += 1;
  if (password.length >= 12) score += 1;
  if (/[a-z]/.test(password) && /[A-Z]/.test(password)) score += 1;
  if (/\d/.test(password)) score += 1;
  if (/[^A-Za-z0-9]/.test(password)) score += 1;
  return score;
}

const STRENGTH = ["Too short", "Weak", "Okay", "Good", "Strong"];

export function AuthForm({ mode, onDone }: { mode: "login" | "signup"; onDone?: () => void }) {
  const { refresh, googleClientId } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const next = safeNext(params.get("next"));
  const nameId = useId();
  const emailId = useId();
  const passwordId = useId();
  const googleHost = useRef<HTMLDivElement>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [error, setError] = useState("");
  const [fieldError, setFieldError] = useState("");
  const [busy, setBusy] = useState(false);
  const score = strength(password);

  const googleReady = Boolean(googleClientId);

  useEffect(() => {
    if (!googleClientId || !googleHost.current) return;
    const host = googleHost.current;
    const clientId = googleClientId;
    let cancelled = false;
    function render() {
      if (cancelled || !window.google || !host) return;
      window.google.accounts.id.initialize({
        client_id: clientId,
        callback: (response) => {
          void apiJson("/api/auth/google", { method: "POST", body: JSON.stringify({ credential: response.credential }) })
            .then(async () => {
              await refresh();
              if (onDone) onDone();
              else navigate(next);
            })
            .catch((reason: unknown) => setError(reason instanceof Error ? reason.message : "Google sign-in failed."));
        },
      });
      host.replaceChildren();
      window.google.accounts.id.renderButton(host, { theme: "outline", size: "large", text: "continue_with", width: "320" });
    }
    if (window.google) render();
    else {
      const script = document.createElement("script");
      script.src = "https://accounts.google.com/gsi/client";
      script.async = true;
      script.onload = render;
      document.head.appendChild(script);
    }
    return () => {
      cancelled = true;
    };
  }, [googleClientId, navigate, next, onDone, refresh]);

  const other = mode === "login" ? "/signup" : "/login";

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    if (mode === "signup" && name.trim().length < 1) {
      setFieldError("Enter your name.");
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setFieldError("Enter a valid email address.");
      return;
    }
    if (password.length < 8) {
      setFieldError("Use at least 8 characters.");
      return;
    }
    setFieldError("");
    setBusy(true);
    try {
      await apiJson(mode === "login" ? "/api/auth/login" : "/api/auth/signup", {
        method: "POST",
        body: JSON.stringify(mode === "login" ? { email, password } : { name, email, password }),
      });
      readCookie("csrf_token");
      await refresh();
      if (onDone) onDone();
      else navigate(next);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="auth-form" onSubmit={(event) => void onSubmit(event)} noValidate>
      <h1>{mode === "login" ? "Log in" : "Create an account"}</h1>
      <BackendNotice />
      <p className="lede">{mode === "login" ? "Pick up your audits." : "Save audits, reports, and URL checks."}</p>
      {mode === "signup" ? (
        <label htmlFor={nameId}>
          Name
          <input id={nameId} name="name" autoComplete="name" value={name} onChange={(event) => setName(event.target.value)} required />
        </label>
      ) : null}
      <label htmlFor={emailId}>
        Email
        <input id={emailId} name="email" type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
      </label>
      <label htmlFor={passwordId}>
        Password
        <span className="password-row">
          <input
            id={passwordId}
            name="password"
            type={show ? "text" : "password"}
            autoComplete={mode === "login" ? "current-password" : "new-password"}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            minLength={8}
            aria-describedby={`${passwordId}-strength`}
          />
          <button type="button" className="button" aria-pressed={show} onClick={() => setShow((value) => !value)}>
            {show ? <EyeOff size={16} aria-hidden="true" /> : <Eye size={16} aria-hidden="true" />}
            {show ? "Hide" : "Show"}
          </button>
        </span>
      </label>
      <div className="strength" id={`${passwordId}-strength`}>
        <span className="strength-meter" aria-hidden="true">
          {[0, 1, 2, 3].map((bar) => (
            <i key={bar} className={score > bar ? "on" : ""} />
          ))}
        </span>
        <span>{password ? STRENGTH[Math.min(score, 4)] : "At least 8 characters"}</span>
      </div>
      <p className="auth-live" role="alert" aria-live="assertive">
        {fieldError || error}
      </p>
      <button className="button button-solid" type="submit" disabled={busy}>
        {busy ? "Working…" : mode === "login" ? "Log in" : "Create account"}
      </button>
      {googleReady ? <div className="google-host" ref={googleHost} /> : null}
      <p className="auth-links">
        <Link to={`${other}?next=${encodeURIComponent(next)}`}>{mode === "login" ? "Need an account? Sign up" : "Already have an account? Log in"}</Link>
        <Link to="/forgot">Forgot password</Link>
      </p>
    </form>
  );
}

function Assemble() {
  return (
    <aside className="auth-stage" aria-hidden="true">
      <div className="assemble">
        <i />
        <i />
        <i />
      </div>
      <p>Session assembling</p>
    </aside>
  );
}

export function LoginRoute() {
  return (
    <section className="auth-split">
      <div className="glass auth-panel">
        <AuthForm mode="login" />
      </div>
      <Assemble />
    </section>
  );
}

export function SignupRoute() {
  return (
    <section className="auth-split">
      <div className="glass auth-panel">
        <AuthForm mode="signup" />
      </div>
      <Assemble />
    </section>
  );
}

export function ForgotRoute() {
  return (
    <section className="auth-split">
      <div className="glass auth-panel">
        <h1>Forgot password</h1>
        <BackendNotice />
        <p className="lede">Password reset is not wired up yet. Create a new account or log in with the one you already have.</p>
        <p className="auth-links">
          <Link to="/login">Back to log in</Link>
        </p>
      </div>
      <Assemble />
    </section>
  );
}

export function AuthModal({ mode, onClose }: { mode: "login" | "signup"; onClose: () => void }) {
  const titleId = useId();
  const panel = useRef<HTMLDivElement>(null);
  const shown = useMemo(() => mode, [mode]);
  useEffect(() => {
    panel.current?.querySelector<HTMLElement>("input, button")?.focus();
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="auth-modal" role="presentation" onMouseDown={onClose}>
      <div
        className="glass auth-panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        ref={panel}
        onMouseDown={(event) => event.stopPropagation()}
      >
        <p id={titleId} className="sr">
          {shown === "login" ? "Log in" : "Sign up"}
        </p>
        <button type="button" className="button auth-close" onClick={onClose}>
          Close
        </button>
        <AuthForm mode={shown} onDone={onClose} />
      </div>
    </div>
  );
}

declare global {
  interface Window {
    google?: {
      accounts: {
        id: {
          initialize: (config: { client_id: string; callback: (response: { credential: string }) => void }) => void;
          renderButton: (parent: HTMLElement, options: Record<string, string | number>) => void;
        };
      };
    };
  }
}
