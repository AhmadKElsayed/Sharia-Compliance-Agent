// Mirrors app/schemas.py. The backend maps its internal types into these
// explicitly, so this is the stable public contract.

export type Verdict = "COMPLIANT" | "NON_COMPLIANT" | "NEEDS_REVIEW" | "IRRELEVANT";
export type Severity = "PROHIBITED" | "CONDITIONAL" | "UNRESOLVED" | "PERMISSIBLE";
/** Language of the question, the edition searched and the model's text. */
export type ContentLang = "en" | "ar";

export interface Citation {
  chunk_id: string;
  doc_id: string;
  section: string;
  title: string;
  quote: string;
}

export interface Finding {
  issue: string;
  severity: Severity;
  explanation: string;
  citations: Citation[];
}

export interface RetrievedChunk {
  chunk_id: string;
  score: number;
  doc_id: string;
  citation: string;
}

export interface AssessResponse {
  trace_id: string;
  query: string;
  /** Absent from assessments saved to history before Arabic support. */
  lang?: ContentLang;
  verdict: Verdict;
  confidence: number;
  rule: string;
  rationale: string;
  summary: string;
  findings: Finding[];
  open_questions: string[];
  recommended_actions: string[];
  retrieved_chunks: RetrievedChunk[];
  rejected_citations: string[];
  model: string;
  latency_ms: number;
  disclaimer: string;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  version: string;
  corpus_chunks: number;
  collection: string;
  chat_model: string;
  embedding_model: string;
  dependencies: { name: string; ok: boolean; detail: string }[];
  missing_config: string[];
}

export interface ErrorEnvelope {
  trace_id: string;
  error: { code: string; message: string };
}

export const QUERY_MIN = 3;
export const QUERY_MAX = 4000;
