import {
  CircleCheck,
  CircleHelp,
  OctagonX,
  TriangleAlert,
  type LucideIcon,
} from "lucide-react";
import type { Severity, Verdict } from "@/api/types";

/**
 * One place that decides how a verdict or severity looks. Every component reads
 * from here, so a colour can never disagree between the banner, the badge and
 * the history list.
 */
export interface Tone {
  /** Text colour. */
  text: string;
  /** Soft tinted surface. */
  soft: string;
  /** Solid fill (dots, meters). */
  solid: string;
  /** Border tint. */
  border: string;
}

const TONES = {
  compliant: {
    text: "text-compliant",
    soft: "bg-compliant/10",
    solid: "bg-compliant",
    border: "border-compliant/30",
  },
  noncompliant: {
    text: "text-noncompliant",
    soft: "bg-noncompliant/10",
    solid: "bg-noncompliant",
    border: "border-noncompliant/30",
  },
  review: {
    text: "text-review",
    soft: "bg-review/12",
    solid: "bg-review",
    border: "border-review/35",
  },
  neutral: {
    text: "text-neutral",
    soft: "bg-neutral/10",
    solid: "bg-neutral",
    border: "border-neutral/30",
  },
} satisfies Record<string, Tone>;

export const VERDICT_STYLE: Record<Verdict, { tone: Tone; icon: LucideIcon }> = {
  COMPLIANT: { tone: TONES.compliant, icon: CircleCheck },
  NON_COMPLIANT: { tone: TONES.noncompliant, icon: OctagonX },
  NEEDS_REVIEW: { tone: TONES.review, icon: TriangleAlert },
  IRRELEVANT: { tone: TONES.neutral, icon: CircleHelp },
};

export const SEVERITY_STYLE: Record<Severity, Tone> = {
  PROHIBITED: TONES.noncompliant,
  UNRESOLVED: TONES.review,
  CONDITIONAL: TONES.review,
  PERMISSIBLE: TONES.compliant,
};

/** Most serious first: what a reviewer needs to read before anything else. */
export const SEVERITY_ORDER: Severity[] = ["PROHIBITED", "UNRESOLVED", "CONDITIONAL", "PERMISSIBLE"];

export function sortFindings<T extends { severity: Severity }>(findings: T[]): T[] {
  return [...findings].sort(
    (a, b) => SEVERITY_ORDER.indexOf(a.severity) - SEVERITY_ORDER.indexOf(b.severity),
  );
}
