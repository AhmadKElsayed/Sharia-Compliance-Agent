import type { AssessResponse } from "@/api/types";

/**
 * Assessments run in this browser, kept so a reviewer can reopen one without
 * paying for it again. Browser storage can be unavailable (private windows,
 * blocked site data), so every access is guarded and failure means "no history"
 * rather than a broken page.
 */
export interface HistoryEntry {
  id: string;
  savedAt: number;
  result: AssessResponse;
}

export const HISTORY_KEY = "sca.history.v1";
export const HISTORY_LIMIT = 20;

function isEntry(value: unknown): value is HistoryEntry {
  if (!value || typeof value !== "object") return false;
  const v = value as Partial<HistoryEntry>;
  return typeof v.id === "string" && typeof v.savedAt === "number" && !!v.result && typeof v.result.verdict === "string";
}

export function loadHistory(): HistoryEntry[] {
  try {
    const raw = localStorage.getItem(HISTORY_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter(isEntry) : [];
  } catch {
    return [];
  }
}

function write(entries: HistoryEntry[]): void {
  try {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(entries));
  } catch {
    // Quota exceeded or storage blocked: history is a convenience, not a record.
  }
}

/** Add to the front, replacing any entry with the same id, capped at HISTORY_LIMIT. */
export function addToHistory(result: AssessResponse, now = Date.now()): HistoryEntry[] {
  const entry: HistoryEntry = { id: result.trace_id, savedAt: now, result };
  const next = [entry, ...loadHistory().filter((e) => e.id !== entry.id)].slice(0, HISTORY_LIMIT);
  write(next);
  return next;
}

export function removeFromHistory(id: string): HistoryEntry[] {
  const next = loadHistory().filter((e) => e.id !== id);
  write(next);
  return next;
}

export function clearHistory(): void {
  try {
    localStorage.removeItem(HISTORY_KEY);
  } catch {
    // ignore
  }
}
