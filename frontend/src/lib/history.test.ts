import { afterEach, describe, expect, it, vi } from "vitest";
import { HISTORY_KEY, HISTORY_LIMIT, addToHistory, clearHistory, loadHistory, removeFromHistory } from "./history";
import { makeResult } from "./fixtures";

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
});

describe("history", () => {
  it("adds newest first and de-duplicates by trace id", () => {
    addToHistory(makeResult({ trace_id: "a" }), 1);
    addToHistory(makeResult({ trace_id: "b" }), 2);
    const entries = addToHistory(makeResult({ trace_id: "a", verdict: "COMPLIANT" }), 3);
    expect(entries.map((e) => e.id)).toEqual(["a", "b"]);
    expect(loadHistory()[0].result.verdict).toBe("COMPLIANT");
  });

  it("caps the number of entries", () => {
    for (let i = 0; i < HISTORY_LIMIT + 5; i++) addToHistory(makeResult({ trace_id: `t${i}` }), i);
    const entries = loadHistory();
    expect(entries).toHaveLength(HISTORY_LIMIT);
    expect(entries[0].id).toBe(`t${HISTORY_LIMIT + 4}`);
  });

  it("removes and clears", () => {
    addToHistory(makeResult({ trace_id: "a" }));
    addToHistory(makeResult({ trace_id: "b" }));
    expect(removeFromHistory("a").map((e) => e.id)).toEqual(["b"]);
    clearHistory();
    expect(loadHistory()).toEqual([]);
  });

  it("survives corrupt or foreign data", () => {
    localStorage.setItem(HISTORY_KEY, "{not json");
    expect(loadHistory()).toEqual([]);
    localStorage.setItem(HISTORY_KEY, JSON.stringify([{ id: 1 }, "x", null]));
    expect(loadHistory()).toEqual([]);
  });

  it("treats blocked storage as empty instead of throwing", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("SecurityError");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new Error("QuotaExceeded");
    });
    expect(loadHistory()).toEqual([]);
    expect(() => addToHistory(makeResult())).not.toThrow();
  });
});
