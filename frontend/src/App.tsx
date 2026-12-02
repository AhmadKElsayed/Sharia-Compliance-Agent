import { useCallback, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import type { AssessResponse } from "@/api/types";
import { AboutDialog } from "@/components/AboutDialog";
import { AppHeader } from "@/components/AppHeader";
import { AssessmentProgress } from "@/components/AssessmentProgress";
import { ErrorState } from "@/components/ErrorState";
import { ExamplePrompts } from "@/components/ExamplePrompts";
import { HistorySheet } from "@/components/HistorySheet";
import { HowItWorks } from "@/components/HowItWorks";
import { NotAssessedView } from "@/components/NotAssessedView";
import { QueryComposer } from "@/components/QueryComposer";
import { QueryEcho } from "@/components/QueryEcho";
import { ResultView } from "@/components/ResultView";
import { StatusDot } from "@/components/StatusDot";
import { useAssessment } from "@/hooks/useAssessment";
import { useHealth } from "@/hooks/useHealth";
import { useTheme } from "@/hooks/useTheme";
import { addToHistory, clearHistory, loadHistory, removeFromHistory, type HistoryEntry } from "@/lib/history";

export default function App() {
  const { t } = useTranslation();
  const { theme, toggle: toggleTheme } = useTheme();
  const serviceStatus = useHealth();
  const [draft, setDraft] = useState("");
  const [history, setHistory] = useState<HistoryEntry[]>(() => loadHistory());
  const [historyOpen, setHistoryOpen] = useState(false);
  const [historyOpenedAt, setHistoryOpenedAt] = useState(0);
  const [aboutOpen, setAboutOpen] = useState(false);
  const composerRef = useRef<HTMLTextAreaElement>(null);

  const onResult = useCallback((result: AssessResponse) => setHistory(addToHistory(result)), []);
  const { state, run, cancel, show, reset } = useAssessment(onResult);

  const scrollTop = () => window.scrollTo({ top: 0, behavior: "smooth" });

  const submit = (query: string) => {
    setDraft(query);
    scrollTop();
    void run(query);
  };

  const edit = () => {
    reset();
    scrollTop();
    requestAnimationFrame(() => composerRef.current?.focus());
  };

  const startNew = () => {
    setDraft("");
    edit();
  };

  const pickExample = (query: string) => {
    setDraft(query);
    if (state.status !== "idle") reset();
    scrollTop();
    requestAnimationFrame(() => composerRef.current?.focus());
  };

  const openEntry = (entry: HistoryEntry) => {
    setHistoryOpen(false);
    setDraft(entry.result.query);
    show(entry.result);
    scrollTop();
  };

  const activeEntry =
    state.status === "success" ? history.find((h) => h.id === state.result.trace_id) : undefined;

  return (
    <div className="flex min-h-dvh flex-col">
      <AppHeader
        theme={theme}
        onToggleTheme={toggleTheme}
        onOpenHistory={() => {
          setHistoryOpenedAt(Date.now());
          setHistoryOpen(true);
        }}
        onOpenAbout={() => setAboutOpen(true)}
        onHome={startNew}
        historyCount={history.length}
      />

      <main className="flex-1">
        {state.status === "idle" ? (
          <div className="relative">
            <div className="lattice pointer-events-none absolute inset-x-0 top-0 h-80" aria-hidden="true" />
            <div className="relative mx-auto max-w-3xl space-y-10 px-4 pt-10 pb-16 sm:px-6 sm:pt-16">
              <div className="anim-rise text-center">
                <p className="mb-3 inline-flex items-center gap-2 rounded-full border bg-card px-3 py-1 text-xs font-medium text-muted-foreground">
                  <span className="size-1.5 rounded-full bg-accent" />
                  {t("hero.eyebrow")}
                </p>
                <h1 className="mx-auto max-w-2xl text-3xl leading-tight font-bold tracking-tight text-balance sm:text-4xl">
                  {t("hero.title")}
                </h1>
                <p className="mx-auto mt-4 max-w-2xl leading-relaxed text-pretty text-muted-foreground">
                  {t("hero.subtitle")}
                </p>
              </div>
              <QueryComposer ref={composerRef} value={draft} onChange={setDraft} onSubmit={submit} />
              <ExamplePrompts onPick={pickExample} />
              <HowItWorks />
            </div>
          </div>
        ) : (
          <div className="mx-auto max-w-3xl space-y-5 px-4 py-8 sm:px-6 sm:py-10">
            <div className="print-only mb-2">
              <p className="text-lg font-semibold">{t("app.name")}</p>
              <p className="text-xs">{t("app.tagline")}</p>
            </div>

            <QueryEcho
              query={state.query}
              onEdit={state.status === "pending" ? undefined : edit}
              onNew={state.status === "pending" ? undefined : startNew}
            />

            {state.status === "pending" && <AssessmentProgress startedAt={state.startedAt} onCancel={cancel} />}

            {state.status === "error" && (
              <ErrorState error={state.error} onRetry={() => void run(state.query)} onEdit={edit} />
            )}

            {state.status === "success" && (
              <div className="anim-rise">
                {state.result.verdict === "IRRELEVANT" ? (
                  <NotAssessedView result={state.result} onPick={pickExample} />
                ) : (
                  <ResultView result={state.result} savedAt={activeEntry?.savedAt} />
                )}
              </div>
            )}
          </div>
        )}
      </main>

      <footer className="no-print border-t">
        <div className="mx-auto flex max-w-5xl flex-col gap-2 px-4 py-5 text-xs text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p>{t("footer.disclaimer")}</p>
          <StatusDot status={serviceStatus} />
        </div>
      </footer>

      <HistorySheet
        open={historyOpen}
        onOpenChange={setHistoryOpen}
        entries={history}
        now={historyOpenedAt}
        activeId={activeEntry?.id}
        onSelect={openEntry}
        onRemove={(id) => setHistory(removeFromHistory(id))}
        onClear={() => {
          clearHistory();
          setHistory([]);
        }}
      />
      <AboutDialog open={aboutOpen} onOpenChange={setAboutOpen} />
    </div>
  );
}
