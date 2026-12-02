import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/** "SS-08" + "4/8" → "SS-08 §4/8". */
export function formatClause(docId: string, section: string): string {
  return section ? `${docId} §${section}` : docId;
}

export function formatSeconds(ms: number): string {
  return (ms / 1000).toFixed(ms < 10_000 ? 1 : 0);
}
