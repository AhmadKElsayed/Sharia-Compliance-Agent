import { BookOpenCheck, PenLine, UserCheck } from "lucide-react";
import { useTranslation } from "react-i18next";

export function HowItWorks() {
  const { t } = useTranslation();
  const steps = [
    { icon: PenLine, title: t("how.step1Title"), body: t("how.step1Body") },
    { icon: BookOpenCheck, title: t("how.step2Title"), body: t("how.step2Body") },
    { icon: UserCheck, title: t("how.step3Title"), body: t("how.step3Body") },
  ];
  return (
    <section aria-labelledby="how-title">
      <h2 id="how-title" className="mb-4 text-sm font-medium text-muted-foreground">
        {t("how.title")}
      </h2>
      <ol className="grid gap-4 sm:grid-cols-3">
        {steps.map((s, i) => (
          <li key={s.title} className="rounded-xl border bg-card/60 p-5">
            <div className="mb-3 flex items-center gap-3">
              <span className="flex size-9 items-center justify-center rounded-lg bg-secondary text-secondary-foreground">
                <s.icon className="size-[18px]" />
              </span>
              <span className="text-xs font-semibold tracking-wide text-muted-foreground tabular-nums">0{i + 1}</span>
            </div>
            <h3 className="mb-1.5 font-semibold">{s.title}</h3>
            <p className="text-sm leading-relaxed text-muted-foreground">{s.body}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
