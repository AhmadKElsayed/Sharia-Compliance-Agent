import { useTranslation } from "react-i18next";
import type { ServiceStatus } from "@/hooks/useHealth";
import { cn } from "@/lib/utils";

const DOT: Record<ServiceStatus, string> = {
  checking: "bg-muted-foreground/50",
  waking: "bg-review animate-pulse",
  online: "bg-compliant",
  degraded: "bg-review",
  offline: "bg-noncompliant",
};

export function StatusDot({ status }: { status: ServiceStatus }) {
  const { t } = useTranslation();
  return (
    <span className="inline-flex items-center gap-2 text-xs text-muted-foreground" role="status">
      <span className={cn("size-2 rounded-full", DOT[status])} />
      {t(`status.${status}`)}
    </span>
  );
}
