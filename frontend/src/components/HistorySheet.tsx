import { Clock, Trash2, X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Button } from "@/components/ui/button";
import { Dialog, DialogDescription, DialogTitle, SheetContent } from "@/components/ui/dialog";
import type { HistoryEntry } from "@/lib/history";
import { VERDICT_STYLE } from "@/lib/verdict";
import { cn } from "@/lib/utils";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  entries: HistoryEntry[];
  /** When the sheet was opened; relative times are measured from here. */
  now: number;
  activeId?: string;
  onSelect: (entry: HistoryEntry) => void;
  onRemove: (id: string) => void;
  onClear: () => void;
}

export function HistorySheet({ open, onOpenChange, entries, now, activeId, onSelect, onRemove, onClear }: Props) {
  const { t, i18n } = useTranslation();
  const rtf = new Intl.RelativeTimeFormat(i18n.language, { numeric: "auto" });

  const relative = (ts: number) => {
    const diff = (ts - now) / 1000;
    const abs = Math.abs(diff);
    if (abs < 60) return rtf.format(Math.round(diff), "second");
    if (abs < 3600) return rtf.format(Math.round(diff / 60), "minute");
    if (abs < 86400) return rtf.format(Math.round(diff / 3600), "hour");
    return rtf.format(Math.round(diff / 86400), "day");
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <SheetContent closeLabel={t("history.close")}>
        <div className="border-b p-5 pe-12">
          <DialogTitle className="text-lg font-semibold">{t("history.title")}</DialogTitle>
          <DialogDescription className="mt-1 text-sm text-muted-foreground">{t("history.description")}</DialogDescription>
        </div>

        <div className="flex-1 overflow-y-auto p-3">
          {entries.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center gap-3 p-8 text-center text-sm text-muted-foreground">
              <Clock className="size-8 opacity-40" />
              {t("history.empty")}
            </div>
          ) : (
            <ul className="space-y-1.5">
              {entries.map((e) => {
                const { tone, icon: Icon } = VERDICT_STYLE[e.result.verdict];
                return (
                  <li key={e.id} className="group relative">
                    <button
                      type="button"
                      onClick={() => onSelect(e)}
                      className={cn(
                        "w-full rounded-lg border border-transparent p-3 pe-10 text-start transition-colors hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                        activeId === e.id && "border-border bg-muted",
                      )}
                    >
                      <span className={cn("mb-1 flex items-center gap-1.5 text-xs font-semibold", tone.text)}>
                        <Icon className="size-3.5" />
                        {t(`verdict.${e.result.verdict}`)}
                        <span className="font-normal text-muted-foreground">· {relative(e.savedAt)}</span>
                      </span>
                      <span dir="auto" className="line-clamp-2 block text-sm leading-snug">
                        {e.result.query}
                      </span>
                    </button>
                    <button
                      type="button"
                      onClick={() => onRemove(e.id)}
                      className="absolute end-2 top-2 rounded-md p-1.5 text-muted-foreground opacity-60 hover:bg-card hover:text-foreground hover:opacity-100 focus-visible:opacity-100 sm:opacity-0 sm:group-hover:opacity-100"
                      aria-label={t("history.remove")}
                    >
                      <X className="size-3.5" />
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        {entries.length > 0 && (
          <div className="border-t p-3">
            <Button variant="ghost" size="sm" onClick={onClear} className="w-full text-muted-foreground">
              <Trash2 />
              {t("history.clear")}
            </Button>
          </div>
        )}
      </SheetContent>
    </Dialog>
  );
}
