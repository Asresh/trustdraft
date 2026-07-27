export type Confidence = "high" | "medium" | "low";
export type ItemStatus = "needs_review" | "approved";

export interface LibraryEntry {
  id: number;
  question: string;
  answer: string;
  category: string;
  tags: string;
  created_at: string;
  updated_at: string;
}

export interface QuestionItem {
  id: number;
  position: number;
  question: string;
  draft_answer: string;
  confidence: Confidence;
  rationale: string;
  source_ids: number[];
  retrieval_score: number;
  final_answer: string | null;
  status: ItemStatus;
}

export interface Questionnaire {
  id: number;
  name: string;
  created_at: string;
  items: QuestionItem[];
  demo_mode: boolean;
}

export interface QuestionnaireSummary {
  id: number;
  name: string;
  created_at: string;
  item_count: number;
}

export interface Health {
  status: "ok";
  provider: string;
  model: string;
  demo_mode: boolean;
  has_api_key: boolean;
  library_size: number;
}
