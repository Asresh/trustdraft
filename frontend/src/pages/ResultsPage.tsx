import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError } from "../api";
import type { Questionnaire, QuestionItem } from "../types";
import { Spinner } from "../components/Spinner";
import { ErrorBanner } from "../components/ErrorBanner";
import { QuestionCard } from "../components/QuestionCard";

export function ResultsPage() {
  const { id } = useParams();
  const qid = Number(id);
  const [data, setData] = useState<Questionnaire | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  function load() {
    setLoading(true);
    setError(null);
    api
      .getQuestionnaire(qid)
      .then(setData)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Unexpected error."))
      .finally(() => setLoading(false));
  }

  useEffect(load, [qid]);

  function onItemChange(updated: QuestionItem) {
    setData((prev) =>
      prev ? { ...prev, items: prev.items.map((i) => (i.id === updated.id ? updated : i)) } : prev,
    );
  }

  if (loading) return <Spinner label="Loading questionnaire…" />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data) return null;

  const counts = { high: 0, medium: 0, low: 0 };
  data.items.forEach((i) => (counts[i.confidence] += 1));
  const approved = data.items.filter((i) => i.status === "approved").length;

  return (
    <div>
      <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link to="/history" className="text-sm text-brand-600 hover:text-brand-700">
            ← All questionnaires
          </Link>
          <h1 className="mt-1 text-2xl font-bold text-slate-900">{data.name}</h1>
          <div className="mt-2 flex flex-wrap gap-3 text-sm text-slate-500">
            <span>{data.items.length} questions</span>
            <span className="text-emerald-600">{counts.high} high</span>
            <span className="text-amber-600">{counts.medium} to review</span>
            <span className="text-rose-600">{counts.low} low</span>
            <span>· {approved} approved</span>
          </div>
        </div>
        <a
          href={api.exportCsvUrl(qid)}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm hover:bg-slate-50"
        >
          <svg className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
            <path d="M10 3a1 1 0 011 1v7.586l2.293-2.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 111.414-1.414L9 11.586V4a1 1 0 011-1z" />
            <path d="M4 15a1 1 0 100 2h12a1 1 0 100-2H4z" />
          </svg>
          Export CSV
        </a>
      </div>

      <div className="space-y-4">
        {data.items.map((item, i) => (
          <QuestionCard
            key={item.id}
            item={item}
            index={i}
            questionnaireId={qid}
            onChange={onItemChange}
          />
        ))}
      </div>
    </div>
  );
}
