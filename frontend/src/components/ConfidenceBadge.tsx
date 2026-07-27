import type { Confidence } from "../types";

const STYLES: Record<Confidence, { dot: string; badge: string; label: string }> = {
  high: {
    dot: "bg-emerald-500",
    badge: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
    label: "High confidence",
  },
  medium: {
    dot: "bg-amber-500",
    badge: "bg-amber-50 text-amber-700 ring-amber-600/20",
    label: "Needs review",
  },
  low: {
    dot: "bg-rose-500",
    badge: "bg-rose-50 text-rose-700 ring-rose-600/20",
    label: "Low — human required",
  },
};

export function ConfidenceBadge({ confidence }: { confidence: Confidence }) {
  const s = STYLES[confidence];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ring-1 ring-inset ${s.badge}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${s.dot}`} />
      {s.label}
    </span>
  );
}
