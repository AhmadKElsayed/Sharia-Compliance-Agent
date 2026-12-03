import {
  ArrowRight,
  BookOpenCheck,
  ClipboardList,
  FileSearch,
  Fingerprint,
  Languages,
  Lock,
  PenLine,
  Scale,
  ScanSearch,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { useTranslation } from "react-i18next";
import type { Verdict } from "@/api/types";
import { BrandMark } from "@/components/BrandMark";
import { StatusDot } from "@/components/StatusDot";
import { Button } from "@/components/ui/button";
import { useHealth } from "@/hooks/useHealth";
import { useTheme } from "@/hooks/useTheme";
import { APP_PATH } from "@/lib/router";
import { VERDICT_STYLE } from "@/lib/verdict";
import { cn } from "@/lib/utils";
import { AppLink } from "./AppLink";
import { HeroPreview } from "./HeroPreview";
import { LandingHeader } from "./LandingHeader";

const STATS = ["standards", "clauses", "languages", "time"] as const;

const FEATURES = [
  { key: "cited", icon: BookOpenCheck },
  { key: "rules", icon: Scale },
  { key: "arabic", icon: Languages },
  { key: "questions", icon: ClipboardList },
  { key: "audit", icon: Fingerprint },
  { key: "private", icon: Lock },
] as const;

const STEPS = [
  { key: "describe", icon: PenLine },
  { key: "analyse", icon: ScanSearch },
  { key: "decide", icon: UserCheck },
] as const;

const VERDICTS: Verdict[] = ["COMPLIANT", "NON_COMPLIANT", "NEEDS_REVIEW"];

function SectionHeading({ id, eyebrow, title, subtitle }: { id: string; eyebrow: string; title: string; subtitle?: string }) {
  return (
    <div className="mx-auto mb-12 max-w-2xl text-center">
      <p className="mb-3 text-sm font-semibold text-primary">{eyebrow}</p>
      <h2 id={id} className="text-3xl font-bold tracking-tight text-balance sm:text-4xl">
        {title}
      </h2>
      {subtitle && <p className="mt-4 text-lg leading-relaxed text-pretty text-muted-foreground">{subtitle}</p>}
    </div>
  );
}

function StartButton({ size = "lg", className }: { size?: "lg" | "default"; className?: string }) {
  const { t } = useTranslation();
  return (
    <Button asChild size={size} className={className}>
      <AppLink href={APP_PATH}>
        {t("landing.hero.primary")}
        <ArrowRight className="rtl:-scale-x-100" />
      </AppLink>
    </Button>
  );
}

export function LandingPage() {
  const { t, i18n } = useTranslation();
  const { theme, toggle } = useTheme();
  // Pinging /health also wakes a sleeping instance while the visitor reads.
  const serviceStatus = useHealth();
  const otherLang = i18n.language === "ar" ? "en" : "ar";

  return (
    <div id="top" className="flex min-h-dvh flex-col">
      <LandingHeader theme={theme} onToggleTheme={toggle} />

      <main className="flex-1">
        {/* Hero */}
        <section className="relative overflow-hidden" aria-labelledby="hero-title">
          <div className="lattice pointer-events-none absolute inset-x-0 top-0 h-[36rem]" aria-hidden="true" />
          <div className="relative mx-auto grid max-w-6xl items-center gap-14 px-4 pt-14 pb-20 sm:px-6 sm:pt-20 lg:grid-cols-[1.05fr_1fr] lg:gap-16 lg:pt-24 lg:pb-28">
            <div className="anim-rise text-center lg:text-start">
              <p className="mb-5 inline-flex items-center gap-2 rounded-full border bg-card px-3 py-1 text-xs font-medium text-muted-foreground">
                <span className="size-1.5 rounded-full bg-accent" />
                {t("landing.hero.eyebrow")}
              </p>
              <h1
                id="hero-title"
                className="text-4xl leading-[1.1] font-bold tracking-tight text-balance sm:text-5xl lg:text-[3.4rem]"
              >
                {t("landing.hero.title")}
              </h1>
              <p className="mx-auto mt-6 max-w-xl text-lg leading-relaxed text-pretty text-muted-foreground lg:mx-0">
                {t("landing.hero.subtitle")}
              </p>
              <div className="mt-8 flex flex-col items-center gap-3 sm:flex-row sm:justify-center lg:justify-start">
                <StartButton className="w-full sm:w-auto" />
                <Button asChild variant="outline" size="lg" className="w-full sm:w-auto">
                  <a href="#how">{t("landing.hero.secondary")}</a>
                </Button>
              </div>
              <p className="mt-5 text-sm text-muted-foreground">{t("landing.hero.note")}</p>
            </div>
            <div className="anim-rise mx-auto w-full max-w-lg [animation-delay:120ms] lg:max-w-none">
              <HeroPreview />
            </div>
          </div>
        </section>

        {/* Stats */}
        <section className="border-y bg-card/60" aria-label={t("landing.stats.label")}>
          <dl className="mx-auto grid max-w-6xl grid-cols-2 gap-y-8 px-4 py-10 sm:px-6 lg:grid-cols-4">
            {STATS.map((k, i) => (
              <div
                key={k}
                className={cn("px-4 text-center", i > 0 && "lg:border-s", i % 2 === 1 && "border-s lg:border-s")}
              >
                <dt className="sr-only">{t(`landing.stats.${k}.label`)}</dt>
                <dd>
                  <span className="block text-3xl font-bold tracking-tight text-primary tabular-nums sm:text-4xl">
                    {t(`landing.stats.${k}.value`)}
                  </span>
                  <span className="mt-1.5 block text-sm text-muted-foreground">{t(`landing.stats.${k}.label`)}</span>
                </dd>
              </div>
            ))}
          </dl>
        </section>

        {/* Features */}
        <section id="features" className="scroll-mt-16 py-20 sm:py-28" aria-labelledby="features-title">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <SectionHeading
              id="features-title"
              eyebrow={t("landing.features.eyebrow")}
              title={t("landing.features.title")}
              subtitle={t("landing.features.subtitle")}
            />
            <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {FEATURES.map(({ key, icon: Icon }) => (
                <li
                  key={key}
                  className="group rounded-2xl border bg-card p-6 transition-shadow hover:shadow-lg hover:shadow-primary/5"
                >
                  <span className="mb-5 flex size-11 items-center justify-center rounded-xl bg-secondary text-secondary-foreground transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
                    <Icon className="size-5" />
                  </span>
                  <h3 className="mb-2 text-lg font-semibold">{t(`landing.features.${key}.title`)}</h3>
                  <p className="leading-relaxed text-muted-foreground">{t(`landing.features.${key}.body`)}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* How it works */}
        <section id="how" className="scroll-mt-16 border-y bg-muted/40 py-20 sm:py-28" aria-labelledby="how-title">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <SectionHeading
              id="how-title"
              eyebrow={t("landing.how.eyebrow")}
              title={t("landing.how.title")}
              subtitle={t("landing.how.subtitle")}
            />
            <ol className="relative grid gap-6 md:grid-cols-3">
              <div
                className="absolute inset-x-[16%] top-7 hidden h-px bg-gradient-to-r from-transparent via-border to-transparent md:block"
                aria-hidden="true"
              />
              {STEPS.map(({ key, icon: Icon }, i) => (
                <li key={key} className="relative text-center">
                  <span className="relative mx-auto mb-6 flex size-14 items-center justify-center rounded-2xl border bg-card text-primary shadow-sm">
                    <Icon className="size-6" />
                    <span className="absolute -top-2 -end-2 flex size-6 items-center justify-center rounded-full bg-primary text-[11px] font-bold text-primary-foreground tabular-nums">
                      {i + 1}
                    </span>
                  </span>
                  <h3 className="mb-2 text-lg font-semibold">{t(`landing.how.${key}.title`)}</h3>
                  <p className="mx-auto max-w-xs leading-relaxed text-muted-foreground">
                    {t(`landing.how.${key}.body`)}
                  </p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        {/* Verdicts */}
        <section id="verdicts" className="scroll-mt-16 py-20 sm:py-28" aria-labelledby="verdicts-title">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <SectionHeading
              id="verdicts-title"
              eyebrow={t("landing.verdicts.eyebrow")}
              title={t("landing.verdicts.title")}
              subtitle={t("landing.verdicts.subtitle")}
            />
            <ul className="grid gap-5 md:grid-cols-3">
              {VERDICTS.map((v) => {
                const { tone, icon: Icon } = VERDICT_STYLE[v];
                return (
                  <li key={v} className={cn("rounded-2xl border bg-card p-6", tone.border)}>
                    <div className={cn("mb-5 inline-flex items-center gap-2 rounded-full px-3 py-1.5", tone.soft)}>
                      <Icon className={cn("size-4", tone.text)} />
                      <span className={cn("text-sm font-semibold", tone.text)}>{t(`verdict.${v}`)}</span>
                    </div>
                    <p className="leading-relaxed text-muted-foreground">{t(`verdict.meaning.${v}`)}</p>
                  </li>
                );
              })}
            </ul>
          </div>
        </section>

        {/* Limits */}
        <section id="limits" className="scroll-mt-16 pb-20 sm:pb-28" aria-labelledby="limits-title">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="grid gap-10 rounded-3xl border bg-card p-8 sm:p-12 lg:grid-cols-[1fr_1.1fr] lg:gap-16">
              <div>
                <span className="mb-5 flex size-11 items-center justify-center rounded-xl bg-accent/20 text-foreground">
                  <ShieldCheck className="size-5" />
                </span>
                <h2 id="limits-title" className="text-3xl font-bold tracking-tight text-balance">
                  {t("landing.limits.title")}
                </h2>
                <p className="mt-4 text-lg leading-relaxed text-pretty text-muted-foreground">
                  {t("landing.limits.body")}
                </p>
              </div>
              <div>
                <p className="mb-4 flex items-center gap-2 font-semibold">
                  <FileSearch className="size-4 text-primary" />
                  {t("landing.limits.listTitle")}
                </p>
                <ul className="space-y-4">
                  {[1, 2, 3, 4].map((n) => (
                    <li key={n} className="flex gap-3 leading-relaxed text-muted-foreground">
                      <span className="mt-2.5 size-1.5 shrink-0 rounded-full bg-accent" />
                      {t(`about.limit${n}`)}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </section>

        {/* Call to action */}
        <section className="px-4 pb-20 sm:px-6 sm:pb-28" aria-labelledby="cta-title">
          <div className="relative mx-auto max-w-6xl overflow-hidden rounded-3xl bg-primary px-6 py-16 text-center text-primary-foreground sm:px-12">
            <svg
              className="pointer-events-none absolute -end-16 -top-16 size-72 opacity-15"
              viewBox="0 0 36 36"
              aria-hidden="true"
            >
              <g fill="none" stroke="var(--accent)" strokeWidth="0.6" strokeLinejoin="round">
                <rect x="10.5" y="10.5" width="15" height="15" />
                <rect x="10.5" y="10.5" width="15" height="15" transform="rotate(45 18 18)" />
              </g>
            </svg>
            <svg
              className="pointer-events-none absolute -start-20 -bottom-20 size-80 opacity-10"
              viewBox="0 0 36 36"
              aria-hidden="true"
            >
              <g fill="none" stroke="currentColor" strokeWidth="0.5" strokeLinejoin="round">
                <rect x="10.5" y="10.5" width="15" height="15" />
                <rect x="10.5" y="10.5" width="15" height="15" transform="rotate(45 18 18)" />
              </g>
            </svg>
            <h2 id="cta-title" className="relative mx-auto max-w-2xl text-3xl font-bold tracking-tight text-balance sm:text-4xl">
              {t("landing.cta.title")}
            </h2>
            <p className="relative mx-auto mt-4 max-w-xl text-lg leading-relaxed opacity-85">{t("landing.cta.body")}</p>
            <Button
              asChild
              size="lg"
              className="relative mt-8 bg-primary-foreground text-primary hover:bg-primary-foreground/90"
            >
              <AppLink href={APP_PATH}>
                {t("landing.hero.primary")}
                <ArrowRight className="rtl:-scale-x-100" />
              </AppLink>
            </Button>
          </div>
        </section>
      </main>

      <footer className="border-t">
        <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:px-6 md:grid-cols-[1.4fr_1fr]">
          <div className="space-y-3">
            <div className="flex items-center gap-3">
              <BrandMark className="size-8" />
              <span className="flex items-baseline gap-2">
                <span className="font-bold">{t("app.name")}</span>
                <span className="text-sm text-muted-foreground" lang={otherLang}>
                  {t("app.altName")}
                </span>
              </span>
            </div>
            <p className="max-w-md text-sm leading-relaxed text-muted-foreground">{t("footer.disclaimer")}</p>
            <p className="max-w-md text-xs leading-relaxed text-muted-foreground">{t("landing.footer.affiliation")}</p>
          </div>
          <div className="flex flex-col gap-3 text-sm md:items-end">
            <AppLink href={APP_PATH} className="font-medium text-primary hover:underline">
              {t("landing.footer.openApp")}
            </AppLink>
            <a href="/docs" className="text-muted-foreground hover:text-foreground hover:underline">
              {t("landing.footer.apiDocs")}
            </a>
            <StatusDot status={serviceStatus} />
          </div>
        </div>
      </footer>
    </div>
  );
}
