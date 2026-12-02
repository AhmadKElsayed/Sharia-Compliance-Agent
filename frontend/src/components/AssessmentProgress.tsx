import { useEffect, useState } from "react";
import { Check, Clock, Loader2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

/**
 * The API is synchronous, so these stages are paced by typical timings
 * measured on the backend (parse 3–8s, retrieve ~2s, assess 5–15s) rather than
 * by live events. The last stage stays active until the answer arrives.
 */
const STEPS = [
  { key: "parse", startsAt: 0 },
  { key: "retrieve", startsAt: 5_000 },
  { key: "assess", startsAt: 8_000 },
  { key: "verify", startsAt: 19_000 },
] as const;

const COLD_START_AFTER_MS = 28_000;

export function AssessmentProgress({ startedAt, onCancel }: { startedAt: number; onCancel: () => void }) {
  const { t, i18n } = useTranslation();
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(id);
  }, []);

  const elapsed = Math.max(0, now - startedAt);
  const activeIndex = STEPS.reduce((acc, s, i) => (elapsed >= s.startsAt ? i : acc), 0);

  return (
    <section className="anim-rise overflow-hidden rounded-xl border bg-card shadow-sm" aria-live="polite" aria-busy="true">
      <div className="shimmer h-1" />
      <div className="p-5 sm:p-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-semibold">{t("progress.title")}</h2>
            <p className="mt-0.5 text-sm text-muted-foreground">{t("progress.typical")}</p>
          </div>
          <div className="flex items-center gap-3">
            <span className="flex items-center gap-1.5 text-sm text-muted-foreground tabular-nums">
              <Clock className="size-4" />
              {t("progress.elapsed", { seconds: Math.floor(elapsed / 1000).toLocaleString(i18n.language) })}
            </span>
            <Button variant="outline" size="sm" onClick={onCancel}>
              {t("progress.cancel")}
            </Button>
          </div>
        </div>

        <ol className="space-y-3">
          {STEPS.map((step, i) => {
            const done = i < activeIndex;
            const active = i === activeIndex;
            return (
              <li key={step.key} className="flex items-center gap-3">
                <span
                  className={cn(
                    "flex size-7 shrink-0 items-center justify-center rounded-full border transition-colors",
                    done && "border-primary bg-primary text-primary-foreground",
                    active && "border-primary text-primary",
                    !done && !active && "text-muted-foreground/50",
                  )}
                >
                  {done ? (
                    <Check className="size-4" />
                  ) : active ? (
                    <Loader2 className="size-4 animate-spin" />
                  ) : (
                    <span className="text-xs tabular-nums">{i + 1}</span>
                  )}
                </span>
                <span
                  className={cn(
                    "text-sm",
                    active && "font-medium",
                    !done && !active && "text-muted-foreground",
                  )}
                >
                  {t(`progress.step.${step.key}`)}
                </span>
              </li>
            );
          })}
        </ol>

        {elapsed > COLD_START_AFTER_MS && (
          <p className="anim-fade mt-5 rounded-lg border border-review/30 bg-review/10 px-4 py-3 text-sm">
            {t("progress.coldStart")}
          </p>
        )}
      </div>
    </section>
  );
}
