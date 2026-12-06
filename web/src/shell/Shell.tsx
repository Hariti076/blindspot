import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import {
  ChartColumn,
  Eye,
  GitBranch,
  LayoutGrid,
  Moon,
  PanelLeft,
  Play,
  ScanSearch,
  Search,
  Sun,
  Terminal,
  Workflow,
} from "lucide-react";
import { useEffect, useState, type PointerEvent as ReactPointerEvent } from "react";
import { Link, NavLink, Route, Routes, useLocation } from "react-router";
import { RequireAuth, useAuth } from "../auth";
import { useSiteState } from "../data";
import { retargetField } from "../fieldState";
import { AuditRoute } from "../routes/AuditRoute";
import { AuthModal, ForgotRoute, LoginRoute, SignupRoute } from "../routes/AuthScreens";
import { ExplorerRoute } from "../routes/ExplorerRoute";
import { HistoryRoute } from "../routes/HistoryRoute";
import { Landing } from "../routes/Landing";
import { PipelineRoute } from "../routes/PipelineRoute";
import { PlayRoute } from "../routes/PlayRoute";
import { ResultsRoute } from "../routes/ResultsRoute";
import { RunRoute } from "../routes/RunRoute";
import { SettingsRoute } from "../routes/SettingsRoute";
import { CommandPalette } from "./CommandPalette";
import { Field } from "./Field";

const NAV = [
  { to: "/", label: "Overview", icon: Eye, end: true },
  { to: "/pipeline", label: "Pipeline", icon: Workflow, end: false },
  { to: "/explorer", label: "Explorer", icon: LayoutGrid, end: false },
  { to: "/play", label: "Play", icon: Play, end: false },
  { to: "/results", label: "Results", icon: ChartColumn, end: false },
  { to: "/run", label: "Run it", icon: Terminal, end: false },
  { to: "/audit", label: "Audit", icon: ScanSearch, end: false },
] as const;

const CRUMB: Record<string, string> = {
  "/": "Overview",
  "/pipeline": "Pipeline",
  "/explorer": "Explorer",
  "/play": "Play",
  "/results": "Results",
  "/run": "Run it",
  "/audit": "Audit",
  "/history": "History",
  "/login": "Log in",
  "/signup": "Sign up",
  "/forgot": "Forgot password",
  "/settings": "Settings",
};

export function Shell() {
  const location = useLocation();
  const reduced = useReducedMotion();
  const { data, error } = useSiteState();
  const { user, logout } = useAuth();
  const [theme, setTheme] = useState<"light" | "dark">(document.documentElement.dataset.theme === "light" ? "light" : "dark");
  const [collapsed, setCollapsed] = useState(false);
  const [palette, setPalette] = useState(false);
  const [accountOpen, setAccountOpen] = useState(false);
  const [modal, setModal] = useState<"login" | "signup" | null>(null);

  useEffect(() => {
    retargetField(location.pathname, true);
  }, [location.pathname]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPalette((open) => !open);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  function toggleTheme() {
    const next = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    localStorage.setItem("blindspot-theme", next);
    setTheme(next);
  }

  function glow(event: ReactPointerEvent<HTMLElement>) {
    const target = event.target;
    if (!(target instanceof Element)) return;
    const card = target.closest(".glass");
    if (!(card instanceof HTMLElement)) return;
    const rect = card.getBoundingClientRect();
    card.style.setProperty("--mx", `${event.clientX - rect.left}px`);
    card.style.setProperty("--my", `${event.clientY - rect.top}px`);
  }

  const crumb = CRUMB[location.pathname] ?? "Overview";

  return (
    <div className="shell" data-collapsed={collapsed ? "true" : "false"} data-theme={theme}>
      <Field />
      <a className="skip" href="#main">
        Skip to content
      </a>
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true" />
          <span className="brand-name">Blindspot</span>
        </div>
        <nav className="side-nav" aria-label="Screens">
          {NAV.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink key={item.to} to={item.to} end={item.end} className="side-link">
                {({ isActive }) => (
                  <>
                    {isActive ? <motion.span layoutId="side-pill" className="side-pill" /> : null}
                    <Icon size={18} aria-hidden="true" />
                    <span className="side-label">{item.label}</span>
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>
        <div className="side-foot">
          {user ? (
            <div className="account">
              <button type="button" className="account-button" aria-expanded={accountOpen} aria-haspopup="menu" onClick={() => setAccountOpen((open) => !open)}>
                <span className="avatar" aria-hidden="true">
                  {user.name.slice(0, 1).toUpperCase()}
                </span>
                <span className="side-label">{user.name}</span>
              </button>
              {accountOpen ? (
                <div className="account-menu" role="menu">
                  <p>{user.name}</p>
                  <p>{user.email}</p>
                  <Link to="/history" role="menuitem" onClick={() => setAccountOpen(false)}>
                    History
                  </Link>
                  <Link to="/settings" role="menuitem" onClick={() => setAccountOpen(false)}>
                    Settings
                  </Link>
                  <button
                    type="button"
                    role="menuitem"
                    onClick={() => {
                      setAccountOpen(false);
                      void logout();
                    }}
                  >
                    Log out
                  </button>
                </div>
              ) : null}
            </div>
          ) : null}
          <p>Designed and built by Hariti</p>
          <p>Innodata AI Hackathon</p>
          <button type="button" className="side-collapse" onClick={() => setCollapsed((value) => !value)} aria-expanded={!collapsed}>
            <PanelLeft size={16} aria-hidden="true" />
            <span className="side-label">{collapsed ? "Expand" : "Collapse"}</span>
          </button>
        </div>
      </aside>
      <header className="topbar">
        <nav className="crumb" aria-label="Breadcrumb">
          <ol>
            <li>Blindspot</li>
            <li aria-current="page">{crumb}</li>
          </ol>
        </nav>
        <button type="button" className="command-button" onClick={() => setPalette(true)}>
          <Search size={15} aria-hidden="true" />
          Search
          <kbd>Ctrl K</kbd>
        </button>
        <a className="icon-link" href="https://github.com/Hariti076/blindspot">
          <GitBranch size={16} aria-hidden="true" />
          GitHub
        </a>
        <button type="button" className="theme" onClick={toggleTheme} aria-pressed={theme === "dark"}>
          {theme === "dark" ? <Sun size={16} aria-hidden="true" /> : <Moon size={16} aria-hidden="true" />}
          {theme === "dark" ? "Light" : "Dark"}
        </button>
        {user ? (
          <div className="top-account">
            <button type="button" className="account-button" aria-expanded={accountOpen} aria-haspopup="menu" onClick={() => setAccountOpen((open) => !open)}>
              <span className="avatar" aria-hidden="true">
                {user.name.slice(0, 1).toUpperCase()}
              </span>
            </button>
            {accountOpen ? (
              <div className="account-menu" role="menu">
                <p>{user.name}</p>
                <p>{user.email}</p>
                <Link to="/history" role="menuitem" onClick={() => setAccountOpen(false)}>
                  History
                </Link>
                <Link to="/settings" role="menuitem" onClick={() => setAccountOpen(false)}>
                  Settings
                </Link>
                <button type="button" role="menuitem" onClick={() => void logout().then(() => setAccountOpen(false))}>
                  Log out
                </button>
              </div>
            ) : null}
          </div>
        ) : (
          <div className="auth-actions">
            <button type="button" className="button" onClick={() => setModal("login")}>
              Log in
            </button>
            <button type="button" className="button button-solid" onClick={() => setModal("signup")}>
              Sign up
            </button>
          </div>
        )}
      </header>
      <main id="main" className="stage" onPointerMove={glow}>
        {error ? (
          <p className="loading" role="alert">
            {error}
          </p>
        ) : null}
        {data ? (
          <AnimatePresence initial={false}>
            <motion.div
              key={location.pathname}
              className="route"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: reduced ? 0 : 0.5, ease: [0.22, 1, 0.36, 1] }}
            >
              <Routes location={location}>
                <Route path="/" element={<Landing theme={theme} />} />
                <Route path="/pipeline" element={<PipelineRoute />} />
                <Route path="/explorer" element={<ExplorerRoute />} />
                <Route path="/play" element={<PlayRoute />} />
                <Route path="/results" element={<ResultsRoute theme={theme} />} />
                <Route path="/run" element={<RunRoute />} />
                <Route path="/audit" element={<AuditRoute />} />
                <Route path="/login" element={<LoginRoute />} />
                <Route path="/signup" element={<SignupRoute />} />
                <Route path="/forgot" element={<ForgotRoute />} />
                <Route
                  path="/history"
                  element={
                    <RequireAuth>
                      <HistoryRoute />
                    </RequireAuth>
                  }
                />
                <Route
                  path="/settings"
                  element={
                    <RequireAuth>
                      <SettingsRoute />
                    </RequireAuth>
                  }
                />
              </Routes>
            </motion.div>
          </AnimatePresence>
        ) : error ? null : (
          <p className="loading">Loading measured tasks.</p>
        )}
      </main>
      <CommandPalette open={palette} onOpenChange={setPalette} />
      {modal ? <AuthModal mode={modal} onClose={() => setModal(null)} /> : null}
    </div>
  );
}
