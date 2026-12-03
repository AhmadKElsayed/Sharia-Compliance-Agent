import { ArrowRight, Languages, Moon, Sun } from "lucide-react";
import { useTranslation } from "react-i18next";
import { BrandMark } from "@/components/BrandMark";
import { Button } from "@/components/ui/button";
import type { Theme } from "@/hooks/useTheme";
import { APP_PATH } from "@/lib/router";
import { AppLink } from "./AppLink";

const SECTIONS = ["features", "how", "verdicts", "limits"] as const;

export function LandingHeader({ theme, onToggleTheme }: { theme: Theme; onToggleTheme: () => void }) {
  const { t, i18n } = useTranslation();
  const nextLang = i18n.language === "ar" ? "en" : "ar";

  return (
    <header className="sticky top-0 z-40 border-b bg-background/80 backdrop-blur supports-[backdrop-filter]:bg-background/65">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-4 sm:px-6">
        <a href="#top" className="flex shrink-0 items-center gap-3 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
          <BrandMark />
          <span className="flex items-baseline gap-2">
            <span className="text-lg font-bold tracking-tight">{t("app.name")}</span>
            <span className="hidden text-sm text-muted-foreground sm:inline" lang={nextLang}>
              {t("app.altName")}
            </span>
          </span>
        </a>

        <nav aria-label={t("landing.nav.label")} className="hidden items-center gap-1 lg:flex">
          {SECTIONS.map((id) => (
            <a
              key={id}
              href={`#${id}`}
              className="rounded-md px-3 py-1.5 text-sm text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
            >
              {t(`landing.nav.${id}`)}
            </a>
          ))}
        </nav>

        <div className="ms-auto flex items-center gap-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => void i18n.changeLanguage(nextLang)}
            aria-label={t("nav.languageLabel")}
            lang={nextLang}
          >
            <Languages />
            <span className={nextLang === "ar" ? "font-[family-name:var(--font-arabic)]" : ""}>{t("nav.language")}</span>
          </Button>
          <Button
            variant="ghost"
            size="icon"
            onClick={onToggleTheme}
            aria-label={theme === "dark" ? t("nav.themeLight") : t("nav.themeDark")}
          >
            {theme === "dark" ? <Sun /> : <Moon />}
          </Button>
          <Button asChild size="sm" className="ms-2 hidden sm:inline-flex">
            <AppLink href={APP_PATH}>
              {t("landing.nav.open")}
              <ArrowRight className="rtl:-scale-x-100" />
            </AppLink>
          </Button>
        </div>
      </div>
    </header>
  );
}
