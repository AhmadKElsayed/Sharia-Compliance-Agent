import { BookMarked } from "lucide-react";
import type { Citation, ContentLang } from "@/api/types";
import { contentProps, formatClause } from "@/lib/utils";

const QUOTES: Record<ContentLang, [string, string]> = { en: ["“", "”"], ar: ["«", "»"] };

export function CitationBlock({ citation, lang }: { citation: Citation; lang?: ContentLang }) {
  const props = contentProps(lang);
  const [open, close] = QUOTES[props.lang];
  return (
    <figure {...props} className="print-avoid-break rounded-lg border bg-muted/40 p-3.5">
      <figcaption className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
        <BookMarked className="size-3.5 text-primary" />
        {/* The clause id reads left to right in both editions: "SS-08 §2/1/1". */}
        <bdi dir="ltr" className="rounded bg-secondary px-1.5 py-0.5 font-mono font-semibold text-secondary-foreground">
          {formatClause(citation.doc_id, citation.section)}
        </bdi>
        <span className="text-muted-foreground">{citation.title}</span>
      </figcaption>
      {citation.quote && (
        <blockquote
          className={`mt-2.5 border-s-2 border-accent ps-3 text-sm leading-relaxed text-foreground/90 ${
            props.lang === "ar" ? "" : "italic"
          }`}
        >
          {open}
          {citation.quote}
          {close}
        </blockquote>
      )}
    </figure>
  );
}
