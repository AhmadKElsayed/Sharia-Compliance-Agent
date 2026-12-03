import { Sparkles } from "lucide-react";
import { useTranslation } from "react-i18next";
import { EXAMPLES, uiContentLang } from "@/lib/examples";
import { contentProps } from "@/lib/utils";

export function ExamplePrompts({ onPick }: { onPick: (query: string) => void }) {
  const { t, i18n } = useTranslation();
  const lang = uiContentLang(i18n.language);
  return (
    <section aria-labelledby="examples-title">
      <h2 id="examples-title" className="mb-3 flex items-center gap-2 text-sm font-medium text-muted-foreground">
        <Sparkles className="size-4 text-accent" />
        {t("examples.title")}
      </h2>
      <div className="grid gap-2.5 sm:grid-cols-2">
        {EXAMPLES.map((ex) => (
          <button
            key={ex.key}
            type="button"
            onClick={() => onPick(ex.query[lang])}
            className="group rounded-lg border bg-card px-4 py-3 text-start transition-colors hover:border-primary/40 hover:bg-secondary/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            <span className="block text-sm font-medium group-hover:text-primary">{t(`examples.${ex.key}`)}</span>
            <span {...contentProps(lang)} className="mt-1 line-clamp-2 block text-start text-xs leading-relaxed text-muted-foreground">
              {ex.query[lang]}
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}
