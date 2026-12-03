import { describe, expect, it } from "vitest";
import { routeFor } from "./router";

describe("routeFor", () => {
  it("sends the root to the landing page", () => {
    expect(routeFor("/")).toBe("landing");
    expect(routeFor("")).toBe("landing");
  });

  it("recognises the app with or without a trailing slash", () => {
    expect(routeFor("/app")).toBe("app");
    expect(routeFor("/app/")).toBe("app");
  });

  it("treats unknown paths as the landing page", () => {
    expect(routeFor("/application")).toBe("landing");
    expect(routeFor("/app/extra")).toBe("landing");
  });
});
