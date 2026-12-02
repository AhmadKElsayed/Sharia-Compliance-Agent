import type { TFunction } from "i18next";
import type { AssessResponse } from "@/api/types";
import { formatClause, formatSeconds } from "./utils";
import { sortFindings } from "./verdict";

/**
 * A plain-text rendering of an assessment, for pasting into an email, a ticket
 * or a review memo. Labels follow the UI language; model output is verbatim.
 */
export function buildReport(r: AssessResponse, t: TFunction, assessedAt?: Date): string {
  const lines: string[] = [];
  const rule = "—".repeat(24);

  lines.push(t("app.name"), rule);
  lines.push(`${t("verdict.label")}: ${t(`verdict.${r.verdict}`)}`);
  if (r.verdict !== "IRRELEVANT") {
    lines.push(`${t("verdict.confidence")}: ${Math.round(r.confidence * 100)}%`);
  }
  lines.push("", `${t("query.label")}:`, r.query);
  if (r.rationale) lines.push("", r.rationale);
  if (r.summary) lines.push("", `${t("result.summary")}:`, r.summary);

  const findings = sortFindings(r.findings);
  if (findings.length) {
    lines.push("", `${t("result.findings")}:`);
    findings.forEach((f, i) => {
      lines.push(`${i + 1}. [${t(`severity.${f.severity}`)}] ${f.issue}`);
      if (f.explanation) lines.push(`   ${f.explanation}`);
      for (const c of f.citations) {
        lines.push(`   • ${formatClause(c.doc_id, c.section)} (${c.title})${c.quote ? `: "${c.quote}"` : ""}`);
      }
    });
  }

  if (r.open_questions.length) {
    lines.push("", `${t("result.openQuestions")}:`, ...r.open_questions.map((q) => `• ${q}`));
  }
  if (r.recommended_actions.length) {
    lines.push("", `${t("result.actions")}:`, ...r.recommended_actions.map((a) => `• ${a}`));
  }

  lines.push("", rule, `${t("result.reference")}: ${r.trace_id}`);
  if (r.model) lines.push(`${t("result.model")}: ${r.model}`);
  if (r.latency_ms) lines.push(`${t("result.duration")}: ${t("result.seconds", { value: formatSeconds(r.latency_ms) })}`);
  if (assessedAt) lines.push(`${t("result.assessedOn")}: ${assessedAt.toISOString()}`);
  if (r.disclaimer) lines.push("", r.disclaimer);

  return lines.join("\n");
}
