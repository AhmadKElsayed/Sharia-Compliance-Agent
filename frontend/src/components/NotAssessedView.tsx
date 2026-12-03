import { MessageCircleQuestion } from "lucide-react";
import { useTranslation } from "react-i18next";
import type { AssessResponse } from "@/api/types";
import { contentProps } from "@/lib/utils";
import { ExamplePrompts } from "./ExamplePrompts";

export function NotAssessedView({ result, onPick }: { result: AssessResponse; onPick: (q: string) => void }) {
  const { t } = useTranslation();
  return (
    <div className="space-y-6">
      <section className="rounded-xl border bg-card p-6 text-center shadow-sm sm:p-8">
        <span className="mx-auto mb-4 flex size-12 items-center justify-center rounded-2xl bg-neutral/10 text-neutral">
          <MessageCircleQuestion className="size-6" />
        </span>
        <h2 className="text-lg font-semibold">{t("notAssessed.title")}</h2>
        <p className="mx-auto mt-2 max-w-lg text-sm leading-relaxed text-muted-foreground">{t("notAssessed.body")}</p>
        {result.rationale && (
          <p {...contentProps(result.lang)} className="mx-auto mt-4 max-w-lg text-xs text-muted-foreground/80 italic">
            {result.rationale}
          </p>
        )}
      </section>
      <ExamplePrompts onPick={onPick} />
    </div>
  );
}
