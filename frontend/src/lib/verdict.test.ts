import { describe, expect, it } from "vitest";
import { SEVERITY_ORDER, SEVERITY_STYLE, VERDICT_STYLE, sortFindings } from "./verdict";
import { makeResult } from "./fixtures";

describe("verdict styles", () => {
  it("covers every verdict and severity the API can return", () => {
    expect(Object.keys(VERDICT_STYLE).sort()).toEqual(["COMPLIANT", "IRRELEVANT", "NEEDS_REVIEW", "NON_COMPLIANT"]);
    expect(Object.keys(SEVERITY_STYLE).sort()).toEqual([...SEVERITY_ORDER].sort());
  });

  it("never colours a prohibition like a permission", () => {
    expect(SEVERITY_STYLE.PROHIBITED.text).toBe(VERDICT_STYLE.NON_COMPLIANT.tone.text);
    expect(SEVERITY_STYLE.PERMISSIBLE.text).toBe(VERDICT_STYLE.COMPLIANT.tone.text);
  });
});

describe("sortFindings", () => {
  it("puts prohibitions first without mutating the input", () => {
    const findings = makeResult().findings;
    const sorted = sortFindings(findings);
    expect(sorted.map((f) => f.severity)).toEqual(["PROHIBITED", "PERMISSIBLE"]);
    expect(findings[0].severity).toBe("PERMISSIBLE");
  });
});
