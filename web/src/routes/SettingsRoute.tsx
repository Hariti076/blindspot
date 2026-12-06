import { useState } from "react";
import { useNavigate } from "react-router";
import { apiJson } from "../api";
import { useAuth } from "../auth";

export function SettingsRoute() {
  const { user, refresh } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function remove() {
    if (!window.confirm("Delete your account, audits, and uploaded images?")) return;
    setBusy(true);
    setError("");
    try {
      await apiJson("/api/auth/me", { method: "DELETE" });
      await refresh();
      navigate("/");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not delete the account.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="settings-screen">
      <div className="glass auth-panel">
        <h1>Settings</h1>
        <p className="lede">
          {user?.name} · {user?.email}
        </p>
        <p>Uploaded screenshots are removed automatically after 30 days. Deleting the account removes the audits as well.</p>
        <button type="button" className="button" onClick={() => void remove()} disabled={busy}>
          {busy ? "Deleting…" : "Delete my account and data"}
        </button>
        <p className="auth-live" role="alert" aria-live="assertive">
          {error}
        </p>
      </div>
    </section>
  );
}
