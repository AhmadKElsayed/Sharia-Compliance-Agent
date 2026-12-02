import { BookMarked } from "lucide-react";
import type { Citation } from "@/api/types";
import { formatClause } from "@/lib/utils";

export function CitationBlock({ citation }: { citation: Citation }) {
  return (
    <figure lang="en" dir="ltr" className="print-avoid-break rounded-lg border bg-muted/40 p-3.5">
      <figcaption className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
        <BookMarked className="size-3.5 text-primary" />
        <span className="rounded bg-secondary px-1.5 py-0.5 font-mono font-semibold text-secondary-foreground">
          {formatClause(citation.doc_id, citation.section)}
        </span>
        <span className="text-muted-foreground">{citation.title}</span>
      </figcaption>
      {citation.quote && (
        <blockquote className="mt-2.5 border-s-2 border-accent ps-3 text-sm leading-relaxed text-foreground/90 italic">
          “{citation.quote}”
        </blockquote>
      )}
    </figure>
  );
}
