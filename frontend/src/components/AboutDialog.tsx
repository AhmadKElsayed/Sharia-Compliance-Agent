import { useTranslation } from "react-i18next";
import type { Verdict } from "@/api/types";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { VERDICT_STYLE } from "@/lib/verdict";
import { cn } from "@/lib/utils";

const VERDICTS: Verdict[] = ["COMPLIANT", "NON_COMPLIANT", "NEEDS_REVIEW", "IRRELEVANT"];

export function AboutDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const { t } = useTranslation();
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent closeLabel={t("about.close")}>
        <div className="border-b p-5 pe-12 sm:p-6">
          <DialogTitle className="text-lg font-semibold">{t("about.title")}</DialogTitle>
          <DialogDescription className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
            {t("about.intro")}
          </DialogDescription>
        </div>
        <div className="space-y-6 overflow-y-auto p-5 text-sm leading-relaxed sm:p-6">
          <section>
            <h3 className="mb-1.5 font-semibold">{t("about.sourceTitle")}</h3>
            <p className="text-muted-foreground">{t("about.source")}</p>
          </section>
          <section>
            <h3 className="mb-2.5 font-semibold">{t("about.verdictsTitle")}</h3>
            <ul className="space-y-2.5">
              {VERDICTS.map((v) => {
                const { tone, icon: Icon } = VERDICT_STYLE[v];
                return (
                  <li key={v} className="flex gap-3">
                    <Icon className={cn("mt-0.5 size-4 shrink-0", tone.text)} />
                    <span>
                      <span className={cn("font-medium", tone.text)}>{t(`verdict.${v}`)}</span>
                      <span className="text-muted-foreground"> — {t(`verdict.meaning.${v}`)}</span>
                    </span>
                  </li>
                );
              })}
            </ul>
          </section>
          <section>
            <h3 className="mb-1.5 font-semibold">{t("about.howTitle")}</h3>
            <p className="text-muted-foreground">{t("about.how")}</p>
          </section>
          <section>
            <h3 className="mb-1.5 font-semibold">{t("about.limitsTitle")}</h3>
            <ul className="list-disc space-y-1 ps-5 text-muted-foreground marker:text-accent">
              {[1, 2, 3, 4].map((n) => (
                <li key={n}>{t(`about.limit${n}`)}</li>
              ))}
            </ul>
          </section>
        </div>
      </DialogContent>
    </Dialog>
  );
}
