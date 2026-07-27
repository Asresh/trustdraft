import { useEffect, useState } from "react";
import { api, ApiError } from "../api";
import type { LibraryEntry } from "../types";
import { Spinner } from "../components/Spinner";
import { ErrorBanner } from "../components/ErrorBanner";

type Draft = { question: string; answer: string; category: string; tags: string };
const EMPTY: Draft = { question: "", answer: "", category: "General", tags: "" };

export function LibraryPage() {
  const [entries, setEntries] = useState<LibraryEntry[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [editId, setEditId] = useState<number | "new" | null>(null);
  const [draft, setDraft] = useState<Draft>(EMPTY);
  const [busy, setBusy] = useState(false);

  function load(q = query) {
    setError(null);
    api
      .listLibrary(q)
      .then(setEntries)
      .catch((e) => setError(e instanceof ApiError ? e.message : "Unexpected error."));
  }

  useEffect(() => load(""), []);

  function startNew() {
    setDraft(EMPTY);
    setEditId("new");
  }
  function startEdit(e: LibraryEntry) {
    setDraft({ question: e.question, answer: e.answer, category: e.category, tags: e.tags });
    setEditId(e.id);
  }

  async function saveDraft() {
    setBusy(true);
    setError(null);
    try {
      if (editId === "new") await api.createLibraryEntry(draft);
      else if (typeof editId === "number") await api.updateLibraryEntry(editId, draft);
      setEditId(null);
      load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Unexpected error.");
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: number) {
    if (!confirm("Delete this library entry?")) return;
    await api.deleteLibraryEntry(id);
    load();
  }

  return (
    <div>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Answer library</h1>
          <p className="mt-1 text-sm text-slate-500">
            Approved Q&amp;A the AI reuses and adapts. {entries?.length ?? "…"} entries.
          </p>
        </div>
        <button
          onClick={startNew}
          className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
        >
          + Add entry
        </button>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          load();
        }}
        className="mb-4"
      >
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onBlur={() => load()}
          placeholder="Search questions, answers, tags…"
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:ring-brand-500"
        />
      </form>

      {error && (
        <div className="mb-4">
          <ErrorBanner message={error} />
        </div>
      )}

      {editId !== null && (
        <div className="mb-6 rounded-xl border border-brand-200 bg-brand-50/40 p-5">
          <h2 className="mb-3 font-semibold text-slate-800">
            {editId === "new" ? "New entry" : "Edit entry"}
          </h2>
          <div className="space-y-3">
            <input
              value={draft.question}
              onChange={(e) => setDraft({ ...draft, question: e.target.value })}
              placeholder="Question"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <textarea
              value={draft.answer}
              onChange={(e) => setDraft({ ...draft, answer: e.target.value })}
              placeholder="Approved answer"
              rows={4}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <div className="flex gap-3">
              <input
                value={draft.category}
                onChange={(e) => setDraft({ ...draft, category: e.target.value })}
                placeholder="Category"
                className="w-1/2 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                value={draft.tags}
                onChange={(e) => setDraft({ ...draft, tags: e.target.value })}
                placeholder="tags,comma,separated"
                className="w-1/2 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div className="mt-4 flex gap-2">
            <button
              onClick={saveDraft}
              disabled={busy || !draft.question.trim() || !draft.answer.trim()}
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {busy ? "Saving…" : "Save"}
            </button>
            <button
              onClick={() => setEditId(null)}
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {!entries ? (
        <Spinner label="Loading library…" />
      ) : entries.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center text-slate-500">
          No entries found.
        </div>
      ) : (
        <ul className="space-y-3">
          {entries.map((e) => (
            <li key={e.id} className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="flex items-start justify-between gap-4">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-500">
                      {e.category}
                    </span>
                    <span className="text-xs text-slate-400">#{e.id}</span>
                  </div>
                  <p className="mt-1.5 font-medium text-slate-900">{e.question}</p>
                  <p className="mt-1 text-sm text-slate-600">{e.answer}</p>
                </div>
                <div className="flex flex-shrink-0 gap-2">
                  <button
                    onClick={() => startEdit(e)}
                    className="rounded-md border border-slate-300 bg-white px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => remove(e.id)}
                    className="rounded-md border border-rose-200 bg-white px-3 py-1 text-xs font-medium text-rose-600 hover:bg-rose-50"
                  >
                    Delete
                  </button>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
