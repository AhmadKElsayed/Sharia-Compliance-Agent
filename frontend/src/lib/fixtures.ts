import type { AssessResponse } from "@/api/types";

export function makeResult(over: Partial<AssessResponse> = {}): AssessResponse {
  return {
    trace_id: "a4d86abc888f44118649049a6e12b2bd",
    query: "Can we charge a late payment penalty on a Murabaha and keep it as bank income?",
    verdict: "NON_COMPLIANT",
    confidence: 0.869,
    rule: "grounded_prohibition",
    rationale: "Prohibited under: Late payment penalty retained as bank income (riba).",
    summary: "",
    findings: [
      {
        issue: "Permissible markup",
        severity: "PERMISSIBLE",
        explanation: "A disclosed markup is allowed.",
        citations: [],
      },
      {
        issue: "Late payment penalty retained as bank income (riba)",
        severity: "PROHIBITED",
        explanation: "SS-08/4/8 forbids extra payment for delay.",
        citations: [
          {
            chunk_id: "SS-08/4/8",
            doc_id: "SS-08",
            section: "4/8",
            title: "Murabahah",
            quote: "It is not permitted subsequently to demand any extra payment.",
          },
        ],
      },
    ],
    open_questions: ["How is the penalty calculated?"],
    recommended_actions: ["Do not retain the penalty as income."],
    retrieved_chunks: [],
    rejected_citations: [],
    model: "deepseek/deepseek-v4-flash-0731",
    latency_ms: 14573,
    disclaimer: "Decision support only.",
    ...over,
  };
}
