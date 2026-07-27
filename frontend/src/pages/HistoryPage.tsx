import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, ApiError } from "../api";
import type { QuestionnaireSummary } from "../types";
import { Spinner } from "../components/Spinner";
import { ErrorBanner } from "../components/ErrorBanner";

export function HistoryPage() {
  const [items, setItems] = useState<QuestionnaireSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  function load() {
    setError(null);
    api
      .listQuestionnaires()
      .then(setItems)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Unexpected error."));
  }

  useEffect(load, []);

  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!items) return <Spinner label="Loading history…" />;

  return (
    <div>
      <h1 className="mb-6 text-2xl font-bold text-slate-900">Questionnaire history</h1>

      {items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center">
          <p className="text-slate-500">No questionnaires yet.</p>
          <Link
            to="/"
            className="mt-4 inline-block rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
          >
            Draft your first questionnaire
          </Link>
        </div>
      ) : (
        <ul className="divide-y divide-slate-200 overflow-hidden rounded-xl border border-slate-200 bg-white">
          {items.map((q) => (
            <li key={q.id}>
              <Link to={`/q/${q.id}`} className="flex items-center justify-between px-5 py-4 hover:bg-slate-50">
                <div>
                  <p className="font-medium text-slate-900">{q.name}</p>
                  <p className="text-xs text-slate-400">
                    {new Date(q.created_at).toLocaleString()}
                  </p>
                </div>
                <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
                  {q.item_count} question{q.item_count === 1 ? "" : "s"}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
