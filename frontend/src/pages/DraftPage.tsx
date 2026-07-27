import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, ApiError } from "../api";
import { Spinner } from "../components/Spinner";
import { ErrorBanner } from "../components/ErrorBanner";

const SAMPLE = `Do you encrypt customer data at rest?
Is multi-factor authentication required for administrative access?
Do you hold a current SOC 2 Type II report?
What is your data breach notification timeline?
Where is customer data physically stored?`;

export function DraftPage() {
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const questionCount = text.split("\n").filter((l) => l.trim()).length;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const q = await api.createQuestionnaire(name.trim() || "Untitled questionnaire", text);
      navigate(`/q/${q.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unexpected error.");
      setLoading(false);
    }
  }

  if (loading) {
    return <Spinner label={`Drafting answers for ${questionCount} question${questionCount === 1 ? "" : "s"}…`} />;
  }

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Draft questionnaire answers</h1>
        <p className="mt-1 text-slate-500">
          Paste the questions from a security or vendor-assessment questionnaire. TrustDraft
          matches each one against your approved answer library and drafts a response, flagged by
          confidence.
        </p>
      </div>

      {error && (
        <div className="mb-4">
          <ErrorBanner message={error} />
        </div>
      )}

      <form onSubmit={submit} className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div>
          <label htmlFor="name" className="block text-sm font-medium text-slate-700">
            Questionnaire name
          </label>
          <input
            id="name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Globex Vendor Security Assessment"
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:ring-brand-500"
          />
        </div>

        <div>
          <div className="flex items-center justify-between">
            <label htmlFor="questions" className="block text-sm font-medium text-slate-700">
              Questions <span className="text-slate-400">(one per line)</span>
            </label>
            <button
              type="button"
              onClick={() => setText(SAMPLE)}
              className="text-xs font-medium text-brand-600 hover:text-brand-700"
            >
              Load sample questions
            </button>
          </div>
          <textarea
            id="questions"
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={10}
            placeholder={"Do you encrypt customer data at rest?\nIs MFA required for admin access?\n…"}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm focus:border-brand-500 focus:ring-brand-500"
          />
          <p className="mt-1 text-xs text-slate-400">
            {questionCount} question{questionCount === 1 ? "" : "s"} detected. Numbered lists are
            fine — leading numbers are stripped automatically.
          </p>
        </div>

        <button
          type="submit"
          disabled={questionCount === 0}
          className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Draft {questionCount > 0 ? questionCount : ""} answer{questionCount === 1 ? "" : "s"}
        </button>
      </form>
    </div>
  );
}
