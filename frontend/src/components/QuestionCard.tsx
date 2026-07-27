import { useState } from "react";
import { api } from "../api";
import type { QuestionItem } from "../types";
import { ConfidenceBadge } from "./ConfidenceBadge";

export function QuestionCard({
  item,
  index,
  questionnaireId,
  onChange,
}: {
  item: QuestionItem;
  index: number;
  questionnaireId: number;
  onChange: (updated: QuestionItem) => void;
}) {
  const [answer, setAnswer] = useState(item.final_answer ?? item.draft_answer);
  const [saving, setSaving] = useState(false);
  const dirty = answer !== (item.final_answer ?? item.draft_answer);
  const approved = item.status === "approved";

  async function save() {
    setSaving(true);
    try {
      const updated = await api.updateItem(questionnaireId, item.id, { final_answer: answer });
      onChange(updated);
    } finally {
      setSaving(false);
    }
  }

  async function toggleApprove() {
    setSaving(true);
    try {
      const updated = await api.updateItem(questionnaireId, item.id, {
        status: approved ? "needs_review" : "approved",
        final_answer: answer,
      });
      onChange(updated);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div
      className={`rounded-xl border bg-white p-5 shadow-sm ${
        approved ? "border-emerald-300 ring-1 ring-emerald-100" : "border-slate-200"
      }`}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <span className="mt-0.5 flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-slate-100 text-xs font-semibold text-slate-500">
            {index + 1}
          </span>
          <p className="font-medium text-slate-900">{item.question}</p>
        </div>
        <ConfidenceBadge confidence={item.confidence} />
      </div>

      <textarea
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
        rows={4}
        className="mt-3 w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700 focus:border-brand-500 focus:bg-white focus:ring-brand-500"
      />

      <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
        <span>
          {item.rationale}
          {item.source_ids.length > 0 && (
            <> · Sources: {item.source_ids.map((s) => `#${s}`).join(", ")}</>
          )}
        </span>
        <div className="flex items-center gap-2">
          {dirty && (
            <button
              onClick={save}
              disabled={saving}
              className="rounded-md border border-slate-300 bg-white px-3 py-1 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              {saving ? "Saving…" : "Save edit"}
            </button>
          )}
          <button
            onClick={toggleApprove}
            disabled={saving}
            className={`rounded-md px-3 py-1 font-medium disabled:opacity-50 ${
              approved
                ? "bg-emerald-600 text-white hover:bg-emerald-700"
                : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            {approved ? "✓ Approved" : "Approve"}
          </button>
        </div>
      </div>
    </div>
  );
}
