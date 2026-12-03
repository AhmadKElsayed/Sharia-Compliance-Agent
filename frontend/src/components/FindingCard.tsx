import { useTranslation } from "react-i18next";
import type { ContentLang, Finding } from "@/api/types";
import { Badge } from "@/components/ui/badge";
import { SEVERITY_STYLE } from "@/lib/verdict";
import { cn, contentProps } from "@/lib/utils";
import { CitationBlock } from "./CitationBlock";

export function FindingCard({ finding, index, lang }: { finding: Finding; index: number; lang?: ContentLang }) {
  const { t } = useTranslation();
  const tone = SEVERITY_STYLE[finding.severity];
  const text = contentProps(lang);

  return (
    <article className="print-avoid-break relative overflow-hidden rounded-xl border bg-card p-5 shadow-sm">
      <span className={cn("absolute inset-y-0 start-0 w-1", tone.solid)} aria-hidden="true" />
      <header className="mb-2.5 flex flex-wrap items-start gap-x-3 gap-y-2">
        <span className="mt-0.5 text-xs font-semibold text-muted-foreground tabular-nums">{index + 1}.</span>
        <h3 {...text} className="min-w-0 flex-1 text-start font-semibold leading-snug">
          {finding.issue}
        </h3>
        <Badge className={cn(tone.text, tone.soft, tone.border)}>
          <span className={cn("size-1.5 rounded-full", tone.solid)} />
          {t(`severity.${finding.severity}`)}
        </Badge>
      </header>
      {finding.explanation && (
        <p {...text} className="text-sm leading-relaxed text-muted-foreground">
          {finding.explanation}
        </p>
      )}
      <div className="mt-4">
        <h4 className="mb-2 text-xs font-semibold tracking-wide text-muted-foreground uppercase">
          {t("result.citations")}
        </h4>
        {finding.citations.length ? (
          <div className="space-y-2">
            {finding.citations.map((c) => (
              <CitationBlock key={`${c.chunk_id}-${c.quote.slice(0, 24)}`} citation={c} lang={lang} />
            ))}
          </div>
        ) : (
          <p className="text-sm text-muted-foreground italic">{t("result.noCitations")}</p>
        )}
      </div>
    </article>
  );
}
