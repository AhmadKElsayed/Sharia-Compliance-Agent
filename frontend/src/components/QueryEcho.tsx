import { Pencil, Plus } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Button } from "@/components/ui/button";

interface Props {
  query: string;
  onEdit?: () => void;
  onNew?: () => void;
}

export function QueryEcho({ query, onEdit, onNew }: Props) {
  const { t } = useTranslation();
  return (
    <section className="rounded-xl border bg-muted/50 p-4 sm:p-5">
      <div className="mb-2 flex items-center justify-between gap-2">
        <h2 className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">{t("query.label")}</h2>
        <div className="no-print flex gap-1">
          {onEdit && (
            <Button variant="ghost" size="sm" onClick={onEdit}>
              <Pencil />
              {t("query.edit")}
            </Button>
          )}
          {onNew && (
            <Button variant="ghost" size="sm" onClick={onNew}>
              <Plus />
              {t("query.new")}
            </Button>
          )}
        </div>
      </div>
      <p dir="auto" className="text-[15px] leading-relaxed whitespace-pre-wrap">
        {query}
      </p>
    </section>
  );
}
