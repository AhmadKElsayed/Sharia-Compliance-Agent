import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, assess, isAbort, toApiError } from "./client";
import { makeResult } from "@/lib/fixtures";

const json = (status: number, body: unknown, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", ...headers } });

afterEach(() => vi.unstubAllGlobals());

describe("toApiError", () => {
  it("reads the backend error envelope", async () => {
    const err = await toApiError(
      json(502, { trace_id: "t1", error: { code: "upstream_llm_error", message: "down" } }),
    );
    expect(err).toMatchObject({ code: "upstream_llm_error", message: "down", status: 502, traceId: "t1" });
  });

  it("maps FastAPI's own 422 body to a validation error", async () => {
    const err = await toApiError(json(422, { detail: [{ msg: "too short" }] }, { "x-trace-id": "t2" }));
    expect(err).toMatchObject({ code: "validation", status: 422, traceId: "t2" });
  });

  it("falls back to the status for non-JSON bodies", async () => {
    const err = await toApiError(new Response("<html>Bad gateway</html>", { status: 504 }));
    expect(err.code).toBe("http_504");
  });
});

describe("assess", () => {
  it("returns the parsed result", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(json(200, makeResult())));
    await expect(assess("hello there")).resolves.toMatchObject({ verdict: "NON_COMPLIANT" });
  });

  it("reports a network failure as ApiError('network')", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    await expect(assess("hello there")).rejects.toMatchObject({ code: "network" });
  });

  it("surfaces a user cancel as an AbortError, not an ApiError", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((_url: string, init: RequestInit) =>
        new Promise((_, reject) =>
          init.signal!.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError"))),
        ),
      ),
    );
    const controller = new AbortController();
    const pending = assess("hello there", controller.signal);
    controller.abort();
    const err = await pending.catch((e: unknown) => e);
    expect(isAbort(err)).toBe(true);
    expect(err).not.toBeInstanceOf(ApiError);
  });
});
