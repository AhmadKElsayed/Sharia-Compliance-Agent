import { describe, expect, it } from "vitest";
import i18n from "i18next";
import en from "@/i18n/en.json";
import { buildReport } from "./report";
import { makeResult } from "./fixtures";

describe("buildReport", () => {
  it("includes the verdict, clause references, and the reference id", async () => {
    const t = await i18n.createInstance().init({ lng: "en", resources: { en: { translation: en } } });
    const text = buildReport(makeResult(), t);
    expect(text).toContain("Assessment: Non-compliant");
    expect(text).toContain("SS-08 §4/8 (Murabahah)");
    expect(text).toContain("Reference ID: a4d86abc888f44118649049a6e12b2bd");
    // Most serious finding listed first.
    expect(text.indexOf("[Prohibited]")).toBeLessThan(text.indexOf("[Permissible]"));
  });
});
