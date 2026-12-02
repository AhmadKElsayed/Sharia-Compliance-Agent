import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, assess, isAbort } from "@/api/client";
import type { AssessResponse } from "@/api/types";

export type AssessmentState =
  | { status: "idle" }
  | { status: "pending"; query: string; startedAt: number }
  | { status: "success"; query: string; result: AssessResponse; fromHistory: boolean }
  | { status: "error"; query: string; error: ApiError };

/**
 * The single request lifecycle the page renders from. A new run cancels any
 * request still in flight, so a stale answer can never replace a newer one.
 */
export function useAssessment(onResult?: (result: AssessResponse) => void) {
  const [state, setState] = useState<AssessmentState>({ status: "idle" });
  const controllerRef = useRef<AbortController | null>(null);
  const onResultRef = useRef(onResult);
  useEffect(() => {
    onResultRef.current = onResult;
  }, [onResult]);

  useEffect(() => () => controllerRef.current?.abort(), []);

  const run = useCallback(async (query: string) => {
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;
    setState({ status: "pending", query, startedAt: Date.now() });
    try {
      const result = await assess(query, controller.signal);
      if (controller.signal.aborted) return;
      setState({ status: "success", query, result, fromHistory: false });
      onResultRef.current?.(result);
    } catch (err) {
      if (isAbort(err) || controller.signal.aborted) return;
      const error = err instanceof ApiError ? err : new ApiError("default", String(err));
      setState({ status: "error", query, error });
    }
  }, []);

  const cancel = useCallback(() => {
    controllerRef.current?.abort();
    controllerRef.current = null;
    setState({ status: "idle" });
  }, []);

  const show = useCallback((result: AssessResponse) => {
    controllerRef.current?.abort();
    setState({ status: "success", query: result.query, result, fromHistory: true });
  }, []);

  const reset = useCallback(() => {
    controllerRef.current?.abort();
    setState({ status: "idle" });
  }, []);

  return { state, run, cancel, show, reset };
}
