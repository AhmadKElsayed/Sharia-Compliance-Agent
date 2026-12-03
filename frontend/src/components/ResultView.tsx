import { useState } from "react";
import { Check, Copy, HelpCircle, ListChecks, Printer, ShieldAlert, ShieldCheck } from "lucide-react";
import { useTranslation } from "react-i18next";
import type { AssessResponse } from "@/api/types";
import { Button } from "@/components/ui/button";
import { buildReport } from "@/lib/report";
import { contentProps, formatSeconds } from "@/lib/utils";
import { sortFindings } from "@/lib/verdict";
import { FindingCard } from "./FindingCard";
import { VerdictBanner } from "./VerdictBanner";

function useCopy() {
  const [copied, setCopied] = useState<string | null>(null);
  const copy = async (key: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(key);
      setTimeout(() => setCopied((c) => (c === key ? null : c)), 1800);
    } catch {
      // Clipboard blocked (insecure context or permissions); nothing sensible to do.
    }
  };
  return { copied, copy };
}

function SectionTitle({ icon: Icon, children }: { icon: typeof ListChecks; children: React.ReactNode }) {
  return (
    <h3 className="mb-3 flex items-center gap-2 font-semibold">
      <Icon className="size-[18px] text-primary" />
      {children}
    </h3>
  );
}

export function ResultView({ result, savedAt }: { result: AssessResponse; savedAt?: number }) {
  const { t, i18n } = useTranslation();
  const { copied, copy } = useCopy();
  const findings = sortFindings(result.findings);
  const assessedAt = savedAt ? new Date(savedAt) : undefined;
  const text = contentProps(result.lang);

  return (
    <div className="space-y-5">
      <VerdictBanner result={result} />

      <section aria-labelledby="findings-title">
        <div className="mb-3 flex items-baseline justify-between gap-2">
          <h3 id="findings-title" className="flex items-center gap-2 font-semibold">
            <ShieldAlert className="size-[18px] text-primary" />
            {t("result.findings")}
          </h3>
          <span className="text-sm text-muted-foreground">
            {t("result.findingsCount", { count: findings.length })}
          </span>
        </div>
        {findings.length ? (
          <div className="space-y-3">
            {findings.map((f, i) => (
              <FindingCard key={`${i}-${f.issue}`} finding={f} index={i} lang={result.lang} />
            ))}
          </div>
        ) : (
          <p className="rounded-xl border border-dashed p-5 text-sm text-muted-foreground">{t("result.noFindings")}</p>
        )}
        {result.rejected_citations.length > 0 && (
          <p className="mt-3 rounded-lg border border-review/30 bg-review/10 px-4 py-2.5 text-xs">
            {t("result.rejected", { count: result.rejected_citations.length })}
          </p>
        )}
      </section>

      {(result.open_questions.length > 0 || result.recommended_actions.length > 0) && (
        <div className="grid gap-5 md:grid-cols-2">
          {result.open_questions.length > 0 && (
            <section className="print-avoid-break rounded-xl border bg-card p-5 shadow-sm">
              <SectionTitle icon={HelpCircle}>{t("result.openQuestions")}</SectionTitle>
              <p className="mb-3 text-xs leading-relaxed text-muted-foreground">{t("result.openQuestionsHint")}</p>
              <ul {...text} className="space-y-2.5 text-sm leading-relaxed">
                {result.open_questions.map((q) => (
                  <li key={q} className="flex gap-2.5">
                    <span className="mt-2 size-1.5 shrink-0 rounded-full bg-review" />
                    <span>{q}</span>
                  </li>
                ))}
              </ul>
            </section>
          )}
          {result.recommended_actions.length > 0 && (
            <section className="print-avoid-break rounded-xl border bg-card p-5 shadow-sm">
              <SectionTitle icon={ListChecks}>{t("result.actions")}</SectionTitle>
              <ol {...text} className="space-y-2.5 text-sm leading-relaxed">
                {result.recommended_actions.map((a, i) => (
                  <li key={a} className="flex gap-2.5">
                    <span className="flex size-5 shrink-0 items-center justify-center rounded-full bg-secondary text-[11px] font-semibold text-secondary-foreground tabular-nums">
                      {i + 1}
                    </span>
                    <span>{a}</span>
                  </li>
                ))}
              </ol>
            </section>
          )}
        </div>
      )}

      {result.disclaimer && (
        <aside className="print-avoid-break flex gap-3 rounded-xl border border-accent/40 bg-accent/10 p-4 sm:p-5">
          <ShieldCheck className="mt-0.5 size-5 shrink-0 text-accent" />
          <div>
            <p className="text-sm font-semibold">{t("result.disclaimerTitle")}</p>
            <p {...text} className="mt-1 text-start text-sm leading-relaxed text-muted-foreground">
              {result.disclaimer}
            </p>
          </div>
        </aside>
      )}

      <footer className="flex flex-col gap-4 rounded-xl border bg-muted/40 p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5">
        <dl className="grid grid-cols-2 gap-x-6 gap-y-2 text-xs sm:flex sm:flex-wrap">
          <div className="col-span-2">
            <dt className="text-muted-foreground">{t("result.reference")}</dt>
            <dd className="mt-0.5 flex items-center gap-1.5">
              <code className="font-mono text-[12px] break-all" dir="ltr" title={t("result.referenceHint")}>
                {result.trace_id}
              </code>
              <button
                type="button"
                onClick={() => copy("id", result.trace_id)}
                className="no-print rounded p-1 text-muted-foreground hover:bg-muted hover:text-foreground"
                aria-label={t("result.copyId")}
              >
                {copied === "id" ? <Check className="size-3.5 text-compliant" /> : <Copy className="size-3.5" />}
              </button>
            </dd>
          </div>
          {result.latency_ms > 0 && (
            <div>
              <dt className="text-muted-foreground">{t("result.duration")}</dt>
              <dd className="mt-0.5 tabular-nums">{t("result.seconds", { value: formatSeconds(result.latency_ms) })}</dd>
            </div>
          )}
          {assessedAt && (
            <div>
              <dt className="text-muted-foreground">{t("result.assessedOn")}</dt>
              <dd className="mt-0.5">
                {assessedAt.toLocaleString(i18n.language, { dateStyle: "medium", timeStyle: "short" })}
              </dd>
            </div>
          )}
          {result.model && (
            <div className="col-span-2 sm:col-span-1">
              <dt className="text-muted-foreground">{t("result.model")}</dt>
              <dd className="mt-0.5 font-mono text-[12px]" dir="ltr">{result.model}</dd>
            </div>
          )}
        </dl>
        <div className="no-print flex shrink-0 gap-2">
          <Button variant="outline" size="sm" onClick={() => copy("report", buildReport(result, t, assessedAt))}>
            {copied === "report" ? <Check className="text-compliant" /> : <Copy />}
            {copied === "report" ? t("result.copied") : t("result.copy")}
          </Button>
          <Button variant="outline" size="sm" onClick={() => window.print()}>
            <Printer />
            {t("result.print")}
          </Button>
        </div>
      </footer>
    </div>
  );
}
