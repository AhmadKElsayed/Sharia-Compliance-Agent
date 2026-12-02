import type { AssessResponse, ErrorEnvelope, HealthResponse } from "./types";

/**
 * Any failure the UI must explain. `code` is the backend's error code when it
 * sent one, otherwise a client-side code: network, timeout, validation,
 * bad_response, http_<status>.
 */
export class ApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly traceId: string | null;

  constructor(code: string, message: string, status = 0, traceId: string | null = null) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.traceId = traceId;
  }
}

/** Cold start (~50s) plus the slowest assessment (~25s), with headroom. */
export const ASSESS_TIMEOUT_MS = 120_000;

function isEnvelope(body: unknown): body is ErrorEnvelope {
  if (!body || typeof body !== "object") return false;
  const err = (body as { error?: unknown }).error;
  return !!err && typeof err === "object" && typeof (err as { code?: unknown }).code === "string";
}

/** Turn a non-2xx response into an ApiError, reading the error envelope when present. */
export async function toApiError(res: Response): Promise<ApiError> {
  const headerTrace = res.headers.get("x-trace-id");
  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    // Non-JSON error page (e.g. a proxy); fall through to the status code.
  }
  if (isEnvelope(body)) {
    return new ApiError(body.error.code, body.error.message, res.status, body.trace_id || headerTrace);
  }
  if (res.status === 422) {
    return new ApiError("validation", "The request was rejected as invalid.", 422, headerTrace);
  }
  return new ApiError(`http_${res.status}`, res.statusText || "Request failed", res.status, headerTrace);
}

export async function assess(query: string, signal?: AbortSignal): Promise<AssessResponse> {
  const controller = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, ASSESS_TIMEOUT_MS);
  const onAbort = () => controller.abort();
  signal?.addEventListener("abort", onAbort, { once: true });

  try {
    const res = await fetch("/assess", {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ query }),
      signal: controller.signal,
    });
    if (!res.ok) throw await toApiError(res);
    try {
      return (await res.json()) as AssessResponse;
    } catch {
      throw new ApiError("bad_response", "The server returned an unreadable response.", res.status);
    }
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if (controller.signal.aborted) {
      if (timedOut) throw new ApiError("timeout", "The assessment took too long.");
      throw new DOMException("Aborted", "AbortError");
    }
    throw new ApiError("network", "The service could not be reached.");
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener("abort", onAbort);
  }
}

export async function health(signal?: AbortSignal): Promise<{ ok: boolean; body: HealthResponse | null }> {
  const res = await fetch("/health", { signal, headers: { Accept: "application/json" } });
  let body: HealthResponse | null = null;
  try {
    body = (await res.json()) as HealthResponse;
  } catch {
    body = null;
  }
  return { ok: res.ok, body };
}

export function isAbort(err: unknown): boolean {
  return err instanceof DOMException && err.name === "AbortError";
}
