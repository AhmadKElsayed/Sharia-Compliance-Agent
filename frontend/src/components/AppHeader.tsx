import { History, Info, Languages, Moon, Sun } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Button } from "@/components/ui/button";
import { BrandMark } from "./BrandMark";
import type { Theme } from "@/hooks/useTheme";

interface Props {
  theme: Theme;
  onToggleTheme: () => void;
  onOpenHistory: () => void;
  onOpenAbout: () => void;
  onHome: () => void;
  historyCount: number;
}

export function AppHeader({ theme, onToggleTheme, onOpenHistory, onOpenAbout, onHome, historyCount }: Props) {
  const { t, i18n } = useTranslation();
  const nextLang = i18n.language === "ar" ? "en" : "ar";

  return (
    <header className="no-print sticky top-0 z-40 border-b bg-background/85 backdrop-blur supports-[backdrop-filter]:bg-background/70">
      <div className="mx-auto flex h-16 max-w-5xl items-center gap-3 px-4 sm:px-6">
        <button
          type="button"
          onClick={onHome}
          className="flex min-w-0 items-center gap-3 rounded-lg text-start focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        >
          <BrandMark />
          <span className="min-w-0">
            <span className="block truncate text-[15px] font-semibold leading-tight">{t("app.name")}</span>
            <span className="hidden truncate text-xs text-muted-foreground sm:block">{t("app.tagline")}</span>
          </span>
        </button>

        <nav className="ms-auto flex items-center gap-1">
          <Button variant="ghost" size="sm" onClick={onOpenHistory} className="relative">
            <History />
            <span className="hidden sm:inline">{t("nav.history")}</span>
            {historyCount > 0 && (
              <span className="min-w-5 rounded-full bg-secondary px-1.5 text-[11px] leading-5 font-semibold text-secondary-foreground tabular-nums">
                {historyCount}
              </span>
            )}
          </Button>
          <Button variant="ghost" size="sm" onClick={onOpenAbout}>
            <Info />
            <span className="hidden sm:inline">{t("nav.about")}</span>
          </Button>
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
        </nav>
      </div>
    </header>
  );
}
