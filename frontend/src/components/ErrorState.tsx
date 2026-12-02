import { AlertCircle, Pencil, RotateCcw } from "lucide-react";
import { useTranslation } from "react-i18next";
import type { ApiError } from "@/api/client";
import { Button } from "@/components/ui/button";

const KNOWN = new Set([
  "network",
  "timeout",
  "validation",
  "upstream_llm_error",
  "not_ready",
  "assessment_failed",
  "internal_error",
  "bad_response",
]);

export function ErrorState({ error, onRetry, onEdit }: { error: ApiError; onRetry: () => void; onEdit: () => void }) {
  const { t } = useTranslation();
  const key = KNOWN.has(error.code) ? error.code : error.status === 503 ? "not_ready" : "default";

  return (
    <section role="alert" className="anim-rise rounded-xl border border-noncompliant/30 bg-card p-5 shadow-sm sm:p-6">
      <div className="flex gap-4">
        <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-noncompliant/10 text-noncompliant">
          <AlertCircle className="size-5" />
        </span>
        <div className="min-w-0 flex-1">
          <h2 className="font-semibold">{t("errors.title")}</h2>
          <p className="mt-1 text-sm leading-relaxed text-muted-foreground">{t(`errors.${key}`)}</p>
          {error.traceId && (
            <p className="mt-3 text-xs text-muted-foreground">
              {t("result.reference")}:{" "}
              <code className="font-mono break-all text-foreground" dir="ltr">
                {error.traceId}
              </code>
            </p>
          )}
          <div className="mt-4 flex flex-wrap gap-2">
            <Button onClick={onRetry}>
              <RotateCcw />
              {t("errors.retry")}
            </Button>
            <Button variant="outline" onClick={onEdit}>
              <Pencil />
              {t("errors.back")}
            </Button>
          </div>
        </div>
      </div>
    </section>
  );
}
