import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import type { AssessResponse, ContentLang } from "@/api/types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/**
 * Language and direction attributes for model-written text. It follows the
 * question, not the UI: an Arabic answer reads right to left inside the English
 * UI, and an English one left to right inside the Arabic UI.
 */
export function contentProps(lang: ContentLang | undefined): { lang: ContentLang; dir: "rtl" | "ltr" } {
  const code = lang ?? "en";
  return { lang: code, dir: code === "ar" ? "rtl" : "ltr" };
}

export function contentLang(result: Pick<AssessResponse, "lang">): ContentLang {
  return result.lang ?? "en";
}

/** "SS-08" + "4/8" → "SS-08 §4/8". */
export function formatClause(docId: string, section: string): string {
  return section ? `${docId} §${section}` : docId;
}

export function formatSeconds(ms: number): string {
  return (ms / 1000).toFixed(ms < 10_000 ? 1 : 0);
}
