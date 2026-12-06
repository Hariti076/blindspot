import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { Navigate, useLocation } from "react-router";
import { api, apiJson, backendConfigured } from "./api";

export type Account = {
  id: number;
  email: string;
  name: string;
  created_at: string;
};

type AuthValue = {
  user: Account | null;
  ready: boolean;
  backend: boolean;
  googleClientId: string | null;
  refresh: () => Promise<void>;
  logout: () => Promise<void>;
};

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Account | null>(null);
  const [ready, setReady] = useState(false);
  const [googleClientId, setGoogleClientId] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    if (!backendConfigured) {
      setUser(null);
      setGoogleClientId(null);
      setReady(true);
      return;
    }
    try {
      const [me, config] = await Promise.all([
        apiJson<{ user: Account | null }>("/api/auth/me"),
        apiJson<{ google_client_id: string | null }>("/api/auth/config"),
      ]);
      setUser(me.user);
      setGoogleClientId(config.google_client_id);
    } catch {
      setUser(null);
    } finally {
      setReady(true);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const logout = useCallback(async () => {
    await api("/api/auth/logout", { method: "POST" });
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, ready, backend: backendConfigured, googleClientId, refresh, logout }),
    [user, ready, googleClientId, refresh, logout],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("AuthProvider missing");
  return value;
}

export function BackendNotice() {
  const { backend } = useAuth();
  if (backend) return null;
  return (
    <p className="backend-notice" role="status">
      Backend not connected. Sign-in and audits need the API. The public screens still work.
    </p>
  );
}

export function RequireAuth({ children }: { children: ReactNode }) {
  const { user, ready } = useAuth();
  const location = useLocation();
  if (!ready) return <p className="loading">Checking session.</p>;
  if (!user) {
    const next = `${location.pathname}${location.search}`;
    return <Navigate to={`/login?next=${encodeURIComponent(next)}`} replace />;
  }
  return children;
}
