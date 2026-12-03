import { BookOpen, ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";
import { SEVERITY_STYLE, VERDICT_STYLE } from "@/lib/verdict";
import { cn } from "@/lib/utils";

/**
 * A static, illustrative rendering of a result, shaped like the real one. It
 * cites standards rather than clause numbers, since those differ between the
 * Arabic and English editions.
 */
export function HeroPreview() {
  const { t } = useTranslation();
  const verdict = VERDICT_STYLE.NON_COMPLIANT;
  const severity = SEVERITY_STYLE.PROHIBITED;
  const VerdictIcon = verdict.icon;
  const confidence = 0.87;

  return (
    <figure className="relative" aria-label={t("landing.preview.label")}>
      <div
        className="absolute -inset-6 -z-10 rounded-[2rem] bg-[radial-gradient(closest-side,color-mix(in_oklch,var(--primary)_18%,transparent),transparent)] blur-2xl"
        aria-hidden="true"
      />
      <div className="overflow-hidden rounded-2xl border bg-card shadow-xl shadow-primary/5">
        <div className="flex items-center justify-between gap-3 border-b bg-muted/50 px-5 py-3">
          <span className="flex gap-1.5" aria-hidden="true">
            <span className="size-2.5 rounded-full bg-border" />
            <span className="size-2.5 rounded-full bg-border" />
            <span className="size-2.5 rounded-full bg-border" />
          </span>
          <span className="text-xs font-medium text-muted-foreground">{t("landing.preview.label")}</span>
        </div>

        <div className="space-y-4 p-5 sm:p-6">
          <div>
            <p className="mb-1 text-[11px] font-semibold tracking-wide text-muted-foreground uppercase">
              {t("query.label")}
            </p>
            <p className="text-sm leading-relaxed">{t("landing.preview.query")}</p>
          </div>

          <div className={cn("flex items-center gap-4 rounded-xl border p-4", verdict.tone.soft, verdict.tone.border)}>
            <VerdictIcon className={cn("size-8 shrink-0", verdict.tone.text)} />
            <div className="min-w-0 flex-1">
              <p className="text-[11px] font-semibold tracking-wide text-muted-foreground uppercase">
                {t("verdict.label")}
              </p>
              <p className={cn("text-lg font-bold", verdict.tone.text)}>{t("verdict.NON_COMPLIANT")}</p>
            </div>
            <div className="w-24 shrink-0">
              <p className="mb-1 flex justify-between text-[11px] text-muted-foreground">
                <span>{t("verdict.confidence")}</span>
                <span className="font-semibold tabular-nums">{Math.round(confidence * 100)}%</span>
              </p>
              <div className="h-1.5 rounded-full bg-background/70">
                <div className={cn("h-full rounded-full", verdict.tone.solid)} style={{ width: `${confidence * 100}%` }} />
              </div>
            </div>
          </div>

          <div className="rounded-xl border p-4">
            <div className="mb-2 flex flex-wrap items-center gap-2">
              <span
                className={cn(
                  "rounded-full border px-2 py-0.5 text-[11px] font-semibold",
                  severity.soft,
                  severity.text,
                  severity.border,
                )}
              >
                {t("severity.PROHIBITED")}
              </span>
              <p className="text-sm font-semibold">{t("landing.preview.finding")}</p>
            </div>
            <p className="text-[13px] leading-relaxed text-muted-foreground">{t("landing.preview.explanation")}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {(["citation1", "citation2"] as const).map((k) => (
                <span
                  key={k}
                  className="inline-flex items-center gap-1.5 rounded-md border bg-secondary/60 px-2 py-1 text-[12px] font-medium text-secondary-foreground"
                >
                  <BookOpen className="size-3.5" />
                  <bdi>{t(`landing.preview.${k}`)}</bdi>
                </span>
              ))}
            </div>
          </div>

          <p className="flex items-center gap-2 text-xs text-muted-foreground">
            <ShieldCheck className="size-4 text-compliant" />
            {t("landing.preview.verified")}
          </p>
        </div>
      </div>
    </figure>
  );
}
