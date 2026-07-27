import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { api } from "../api";
import type { Health } from "../types";

function DemoBanner({ health }: { health: Health }) {
  if (!health.demo_mode) return null;
  return (
    <div className="bg-amber-100 px-4 py-2 text-center text-sm text-amber-900">
      <span className="font-semibold">Demo mode.</span> Answers are reused from the
      closest library entry with no live AI call. Add{" "}
      <code className="rounded bg-amber-200/70 px-1">ANTHROPIC_API_KEY</code> to your
      <code className="rounded bg-amber-200/70 px-1">.env</code> for real drafting.
    </div>
  );
}

const navClass = ({ isActive }: { isActive: boolean }) =>
  `rounded-md px-3 py-2 text-sm font-medium transition ${
    isActive ? "bg-brand-600 text-white" : "text-slate-600 hover:bg-slate-100"
  }`;

export function Layout() {
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
  }, []);

  return (
    <div className="min-h-full">
      {health && <DemoBanner health={health} />}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-white">
              <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m5.6 0a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <span className="text-lg font-semibold text-slate-900">TrustDraft</span>
          </div>
          <nav className="flex items-center gap-1">
            <NavLink to="/" className={navClass} end>
              Draft
            </NavLink>
            <NavLink to="/history" className={navClass}>
              History
            </NavLink>
            <NavLink to="/library" className={navClass}>
              Library
            </NavLink>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-8">
        <Outlet />
      </main>

      <footer className="mx-auto max-w-5xl px-4 py-6 text-xs text-slate-400">
        {health ? (
          <span>
            Provider: <span className="font-medium text-slate-500">{health.provider}</span> ·
            Model: <span className="font-medium text-slate-500">{health.model}</span> ·
            Library: <span className="font-medium text-slate-500">{health.library_size}</span> entries
          </span>
        ) : (
          <span>Connecting to backend…</span>
        )}
      </footer>
    </div>
  );
}
