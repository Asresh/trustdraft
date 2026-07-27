import type {
  Health,
  LibraryEntry,
  Questionnaire,
  QuestionnaireSummary,
} from "./types";

const BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) || "/api";

/** Error carrying the backend's clean, user-facing message + code. */
export class ApiError extends Error {
  code: string;
  status: number;
  constructor(message: string, code: string, status: number) {
    super(message);
    this.code = code;
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...init,
    });
  } catch {
    // Network-level failure (backend down, DNS, offline).
    throw new ApiError(
      "Could not reach the server. Is the backend running?",
      "network_error",
      0,
    );
  }

  if (res.status === 204) return undefined as T;

  const isJson = res.headers.get("content-type")?.includes("application/json");
  const body = isJson ? await res.json() : null;

  if (!res.ok) {
    const message =
      body?.error?.message || `Request failed (${res.status}).`;
    const code = body?.error?.code || "error";
    throw new ApiError(message, code, res.status);
  }
  return body as T;
}

export const api = {
  health: () => request<Health>("/health"),

  // Library
  listLibrary: (q?: string) =>
    request<LibraryEntry[]>(`/library${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  createLibraryEntry: (data: Partial<LibraryEntry>) =>
    request<LibraryEntry>("/library", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateLibraryEntry: (id: number, data: Partial<LibraryEntry>) =>
    request<LibraryEntry>(`/library/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),
  deleteLibraryEntry: (id: number) =>
    request<void>(`/library/${id}`, { method: "DELETE" }),

  // Questionnaires
  createQuestionnaire: (name: string, rawText: string) =>
    request<Questionnaire>("/questionnaires", {
      method: "POST",
      body: JSON.stringify({ name, raw_text: rawText }),
    }),
  listQuestionnaires: () =>
    request<QuestionnaireSummary[]>("/questionnaires"),
  getQuestionnaire: (id: number) =>
    request<Questionnaire>(`/questionnaires/${id}`),
  updateItem: (
    qid: number,
    itemId: number,
    data: { final_answer?: string; status?: string },
  ) =>
    request<QuestionItemPatch>(`/questionnaires/${qid}/items/${itemId}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  exportCsvUrl: (id: number) => `${BASE}/questionnaires/${id}/export.csv`,
};

// The PATCH endpoint returns the updated item shape.
type QuestionItemPatch = Questionnaire["items"][number];
