import { useTranslation } from "react-i18next";
import type { AssessResponse } from "@/api/types";
import { VERDICT_STYLE } from "@/lib/verdict";
import { cn, contentProps } from "@/lib/utils";

export function VerdictBanner({ result }: { result: AssessResponse }) {
  const { t, i18n } = useTranslation();
  const { tone, icon: Icon } = VERDICT_STYLE[result.verdict];
  const pct = Math.round(result.confidence * 100);

  return (
    <section
      className={cn("print-avoid-break overflow-hidden rounded-xl border bg-card shadow-sm", tone.border)}
      aria-labelledby="verdict-title"
    >
      <div className={cn("flex flex-col gap-5 p-5 sm:flex-row sm:items-start sm:p-6", tone.soft)}>
        <span className={cn("flex size-14 shrink-0 items-center justify-center rounded-2xl bg-card shadow-sm", tone.text)}>
          <Icon className="size-8" strokeWidth={2} />
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">{t("verdict.label")}</p>
          <h2 id="verdict-title" className={cn("mt-0.5 text-2xl font-bold tracking-tight sm:text-3xl", tone.text)}>
            {t(`verdict.${result.verdict}`)}
          </h2>
          <p className="mt-1.5 text-sm text-muted-foreground">{t(`verdict.meaning.${result.verdict}`)}</p>
        </div>

        <div className="w-full shrink-0 sm:w-44" title={t("verdict.confidenceHint")}>
          <div className="mb-1.5 flex items-baseline justify-between text-sm">
            <span className="text-muted-foreground">{t("verdict.confidence")}</span>
            <span className="font-semibold tabular-nums" dir="ltr">
              {pct.toLocaleString(i18n.language)}%
            </span>
          </div>
          <div
            className="h-2 overflow-hidden rounded-full bg-card"
            role="meter"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={pct}
            aria-label={t("verdict.confidence")}
          >
            <div className={cn("h-full rounded-full", tone.solid)} style={{ width: `${pct}%` }} />
          </div>
          <p className="mt-1.5 text-[11px] leading-snug text-muted-foreground">{t("verdict.confidenceHint")}</p>
        </div>
      </div>

      {(result.rationale || result.summary) && (
        <div className="space-y-3 border-t p-5 sm:p-6" {...contentProps(result.lang)}>
          {result.summary && <p className="text-[15px] leading-relaxed">{result.summary}</p>}
          {result.rationale && result.rationale !== result.summary && (
            <p className="text-sm leading-relaxed text-muted-foreground">{result.rationale}</p>
          )}
        </div>
      )}
    </section>
  );
}
