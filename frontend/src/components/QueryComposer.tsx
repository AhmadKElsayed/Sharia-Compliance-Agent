import { forwardRef, useState } from "react";
import { ArrowRight, Loader2 } from "lucide-react";
import { useTranslation } from "react-i18next";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { QUERY_MAX, QUERY_MIN } from "@/api/types";
import { cn } from "@/lib/utils";

interface Props {
  value: string;
  onChange: (value: string) => void;
  onSubmit: (query: string) => void;
  busy?: boolean;
}

export function validateQuery(value: string): "tooShort" | "tooLong" | null {
  const trimmed = value.trim();
  if (trimmed.length < QUERY_MIN) return "tooShort";
  if (trimmed.length > QUERY_MAX) return "tooLong";
  return null;
}

export const QueryComposer = forwardRef<HTMLTextAreaElement, Props>(function QueryComposer(
  { value, onChange, onSubmit, busy = false },
  ref,
) {
  const { t, i18n } = useTranslation();
  const [attempted, setAttempted] = useState(false);
  const problem = validateQuery(value);
  const showProblem = problem === "tooLong" || (attempted && problem !== null);
  const length = value.trim().length;

  const submit = () => {
    setAttempted(true);
    if (problem || busy) return;
    onSubmit(value.trim());
  };

  return (
    <form
      className="rounded-xl border bg-card p-3 shadow-sm sm:p-4"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <label htmlFor="query" className="mb-2 block px-1 text-sm font-medium">
        {t("composer.label")}
      </label>
      <Textarea
        id="query"
        ref={ref}
        dir="auto"
        rows={6}
        value={value}
        maxLength={QUERY_MAX + 500}
        placeholder={t("composer.placeholder")}
        aria-invalid={showProblem || undefined}
        aria-describedby="query-help"
        className={cn("min-h-36", showProblem && "border-noncompliant focus-visible:ring-noncompliant")}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
            e.preventDefault();
            submit();
          }
        }}
      />
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 px-1">
        <div id="query-help" className="min-w-0 flex-1 text-xs text-muted-foreground">
          {showProblem && problem ? (
            <span className="text-noncompliant" role="alert">
              {t(`composer.${problem}`, { min: QUERY_MIN, max: QUERY_MAX.toLocaleString(i18n.language) })}
            </span>
          ) : (
            <span>
              <span className="tabular-nums" dir="ltr">
                {length.toLocaleString(i18n.language)} / {QUERY_MAX.toLocaleString(i18n.language)}
              </span>
              <span className="hidden sm:inline"> · {t("composer.shortcut")}</span>
            </span>
          )}
        </div>
        <Button type="submit" size="lg" disabled={busy} className="w-full sm:w-auto">
          {busy ? <Loader2 className="animate-spin" /> : null}
          {busy ? t("composer.submitting") : t("composer.submit")}
          {!busy && <ArrowRight className="rtl:rotate-180" />}
        </Button>
      </div>
      {i18n.language === "ar" && (
        <p className="mt-2 px-1 text-xs text-muted-foreground">{t("composer.englishNote")}</p>
      )}
    </form>
  );
});
