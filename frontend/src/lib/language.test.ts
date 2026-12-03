import { describe, expect, it } from "vitest";
import { EXAMPLES, uiContentLang } from "./examples";
import { makeResult } from "./fixtures";
import { contentLang, contentProps } from "./utils";

const ARABIC_LETTERS = /[ء-ي]/g;

describe("content language", () => {
  it("renders Arabic model text right to left", () => {
    expect(contentProps("ar")).toEqual({ lang: "ar", dir: "rtl" });
    expect(contentProps("en")).toEqual({ lang: "en", dir: "ltr" });
  });

  it("treats assessments saved before Arabic support as English", () => {
    const saved = makeResult();
    delete saved.lang;
    expect(contentLang(saved)).toBe("en");
    expect(contentProps(saved.lang)).toEqual({ lang: "en", dir: "ltr" });
  });

  it("follows the response, not the UI", () => {
    expect(contentLang(makeResult({ lang: "ar" }))).toBe("ar");
  });
});

describe("example prompts", () => {
  it("offers every example in both languages", () => {
    for (const ex of EXAMPLES) {
      expect(ex.query.en.match(ARABIC_LETTERS)).toBeNull();
      expect((ex.query.ar.match(ARABIC_LETTERS) ?? []).length).toBeGreaterThan(20);
    }
  });

  it("picks the example language from the UI language", () => {
    expect(uiContentLang("ar")).toBe("ar");
    expect(uiContentLang("ar-SA")).toBe("ar");
    expect(uiContentLang("en-GB")).toBe("en");
    expect(uiContentLang("fr")).toBe("en");
  });
});
