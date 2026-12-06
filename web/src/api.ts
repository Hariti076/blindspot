/** Empty until the Render origin is set at build time. Public pages never call /api in that case. */
export const backendConfigured = String(import.meta.env.VITE_BACKEND_URL || "").trim().length > 0;

const offline = () =>
  new Response(JSON.stringify({ detail: "Backend not connected" }), {
    status: 503,
    headers: { "Content-Type": "application/json" },
  });

export function readCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

export async function ensureCsrf(): Promise<string> {
  if (!backendConfigured) return "";
  const existing = readCookie("csrf_token");
  if (existing) return existing;
  const response = await fetch("/api/auth/csrf", { credentials: "include" });
  const body = (await response.json()) as { csrf_token: string };
  return body.csrf_token;
}

export async function api(path: string, options: RequestInit = {}, retry = true): Promise<Response> {
  if (!backendConfigured) return offline();
  const headers = new Headers(options.headers);
  const method = (options.method || "GET").toUpperCase();
  if (options.body && !(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (method !== "GET" && method !== "HEAD") {
    headers.set("X-CSRF-Token", readCookie("csrf_token") || (await ensureCsrf()));
  }
  const response = await fetch(path, { ...options, headers, credentials: "include" });
  if (response.status === 401 && retry && !path.startsWith("/api/auth/")) {
    const refreshed = await fetch("/api/auth/refresh", {
      method: "POST",
      credentials: "include",
      headers: { "X-CSRF-Token": readCookie("csrf_token") || "" },
    });
    if (refreshed.ok) return api(path, options, false);
  }
  return response;
}

export async function apiJson<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await api(path, options);
  const body = (await response.json().catch(() => ({}))) as { detail?: string };
  if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Something went wrong.");
  return body as T;
}
