"""Deterministic verdict aggregation.

The LLM produces *findings*; this module produces the *verdict*. Keeping the
decision in plain Python means it is auditable, unit-testable, and identical for
identical findings — none of which is true of asking a model for a label.

The governing principle is asymmetric cost. In compliance review a false
COMPLIANT ships a prohibited product; a false NEEDS_REVIEW costs a reviewer an
hour. Every ambiguous path therefore resolves toward NEEDS_REVIEW.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class Verdict(StrEnum):
    COMPLIANT = "COMPLIANT"
    NON_COMPLIANT = "NON_COMPLIANT"
    NEEDS_REVIEW = "NEEDS_REVIEW"

    IRRELEVANT = "IRRELEVANT"
    """No assessment was performed: the message was not a compliance question.

    The brief names three verdicts, and these remain the only three *assessment*
    outcomes. IRRELEVANT is not a fourth judgement of a product — it says no
    product was judged. Folding this case into NEEDS_REVIEW was worse than a
    schema addition: it told a reviewer that a greeting required their attention,
    and it put greetings into the same bucket as genuinely borderline products,
    which is exactly the population a reviewer works from.
    """


class Severity(StrEnum):
    """How a single finding bears on the overall verdict."""

    PROHIBITED = "PROHIBITED"
    """A clear violation, e.g. a guaranteed return on a deposit."""

    CONDITIONAL = "CONDITIONAL"
    """Permissible only if conditions hold that the query does not establish."""

    UNRESOLVED = "UNRESOLVED"
    """The corpus does not settle the question."""

    PERMISSIBLE = "PERMISSIBLE"
    """Explicitly allowed by a cited clause."""


@dataclass(frozen=True)
class Citation:
    """A pointer into the corpus supporting a finding."""

    chunk_id: str
    doc_id: str
    section: str
    title: str
    quote: str = ""

    def label(self) -> str:
        return f"{self.doc_id} §{self.section}" if self.section else self.doc_id


@dataclass
class Finding:
    """One compliance issue identified in the proposal."""

    issue: str
    severity: Severity
    explanation: str
    citations: list[Citation] = field(default_factory=list)

    @property
    def is_grounded(self) -> bool:
        """True if at least one citation survived verification."""
        return bool(self.citations)

    def to_dict(self) -> dict[str, Any]:
        return {
            "issue": self.issue,
            "severity": self.severity.value,
            "explanation": self.explanation,
            "citations": [
                {
                    "chunk_id": c.chunk_id,
                    "doc_id": c.doc_id,
                    "section": c.section,
                    "title": c.title,
                    "quote": c.quote,
                }
                for c in self.citations
            ],
        }


@dataclass
class VerdictDecision:
    """The verdict, plus the rule that produced it."""

    verdict: Verdict
    rule: str
    rationale: str
    confidence: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "verdict": self.verdict.value,
            "rule": self.rule,
            "rationale": self.rationale,
            "confidence": round(self.confidence, 3),
        }


COVERAGE_THRESHOLD = 0.35


# Fixed text the rules return, in each language the agent answers in. Keyed by
# rule name, so the rule a reviewer sees in the trace is the same whatever the
# language; only the sentence explaining it changes.
RATIONALES: dict[str, dict[str, str]] = {
    "en": {
        "greeting": (
            "Hello. I assess whether a proposed financial product or transaction is "
            "Sharia-compliant, against the AAOIFI Shari'ah Standards. Describe a product "
            "and I will review it — for example: \"Can we offer a savings account paying "
            "a fixed 4% annual return?\""
        ),
        "out_of_scope": (
            "This is not a question about a financial product or transaction, so "
            "no compliance assessment was performed. Describe a product or "
            "transaction and I will review it against the AAOIFI Shari'ah "
            "Standards."
        ),
        "insufficient_corpus_coverage": (
            "Best retrieval score {score:.2f} is below the {threshold} "
            "coverage threshold, so the corpus does not adequately address this query."
        ),
        "no_findings": (
            "No compliance issues were identified, but neither was any clause found "
            "that affirmatively permits the proposal."
        ),
        "prohibited_findings_lost_all_citations": (
            "{count} prohibition(s) were raised but none retained a "
            "verifiable citation after checking them against retrieved text."
        ),
        "grounded_prohibition": "Prohibited under: {issues}.",
        "unresolved_findings": "The corpus does not settle: {issues}.",
        "conditional_findings": (
            "Permissible only if conditions are met that the proposal does not "
            "establish: {issues}."
        ),
        "permissible_but_ungrounded": (
            "No prohibition was identified, but no verifiable citation supports "
            "permissibility either."
        ),
        "all_findings_permissible": (
            "All {count} identified issue(s) are supported by cited clauses "
            "permitting the structure."
        ),
    },
    "ar": {
        "greeting": (
            "مرحبا. أقيم مدى توافق المنتجات والمعاملات المالية المقترحة مع أحكام "
            "الشريعة وفق المعايير الشرعية الصادرة عن هيئة المحاسبة والمراجعة للمؤسسات "
            "المالية الإسلامية (أيوفي). صف منتجا وسأراجعه، مثلا: «هل يجوز أن نقدم "
            "حساب توفير بعائد سنوي ثابت قدره ٤٪؟»"
        ),
        "out_of_scope": (
            "هذه ليست مسألة تتعلق بمنتج أو معاملة مالية، لذا لم يجر أي تقييم شرعي. "
            "صف منتجا أو معاملة وسأراجعها وفق المعايير الشرعية لأيوفي."
        ),
        "insufficient_corpus_coverage": (
            "أعلى درجة استرجاع ({score:.2f}) أقل من حد التغطية ({threshold})، "
            "فالمعايير لا تتناول هذا السؤال بما يكفي."
        ),
        "no_findings": (
            "لم ترصد مخالفات شرعية، ولم يعثر كذلك على بند يجيز المقترح صراحة."
        ),
        "prohibited_findings_lost_all_citations": (
            "أثيرت مخالفات ({count}) لم يبق لأي منها استشهاد يمكن التحقق منه بعد "
            "مطابقتها بالنصوص المسترجعة."
        ),
        "grounded_prohibition": "محظور بموجب: {issues}.",
        "unresolved_findings": "لا تحسم المعايير المسائل الآتية: {issues}.",
        "conditional_findings": (
            "جائز فقط بشروط لا يثبت المقترح تحققها: {issues}."
        ),
        "permissible_but_ungrounded": (
            "لم ترصد مخالفة، لكن لا يوجد كذلك استشهاد يمكن التحقق منه يدعم الجواز."
        ),
        "all_findings_permissible": (
            "جميع المسائل المحددة ({count}) تدعمها بنود مستشهد بها تجيز هذا الهيكل."
        ),
    },
}

ISSUE_SEPARATOR = {"en": ", ", "ar": "، "}

GREETING_REPLY = RATIONALES["en"]["greeting"]


def rationale(rule: str, lang: str = "en", **values: Any) -> str:
    """The sentence explaining ``rule``, in ``lang`` (English if unsupported)."""
    table = RATIONALES.get(lang, RATIONALES["en"])
    return table[rule].format(**values)


def decide(
    findings: list[Finding],
    top_score: float,
    *,
    out_of_scope: bool = False,
    greeting: bool = False,
    coverage_threshold: float = COVERAGE_THRESHOLD,
    lang: str = "en",
) -> VerdictDecision:
    """Aggregate findings into a verdict.

    Rules are evaluated in order; the first match wins, and the rule name is
    recorded so a reviewer can see exactly why the verdict came out as it did.
    ``lang`` changes only the wording of the rationale, never the rule.
    """
    sep = ISSUE_SEPARATOR.get(lang, ISSUE_SEPARATOR["en"])

    def issues_of(group: list[Finding]) -> str:
        return sep.join(sorted({f.issue for f in group}))

    if greeting:
        return VerdictDecision(
            Verdict.IRRELEVANT, "greeting", rationale("greeting", lang), 0.0
        )

    if out_of_scope:
        return VerdictDecision(
            Verdict.IRRELEVANT, "out_of_scope", rationale("out_of_scope", lang), 0.0
        )

    if top_score < coverage_threshold:
        return VerdictDecision(
            Verdict.NEEDS_REVIEW,
            "insufficient_corpus_coverage",
            rationale(
                "insufficient_corpus_coverage",
                lang,
                score=top_score,
                threshold=coverage_threshold,
            ),
            0.25,
        )

    if not findings:
        return VerdictDecision(
            Verdict.NEEDS_REVIEW, "no_findings", rationale("no_findings", lang), 0.3
        )

    prohibited = [f for f in findings if f.severity is Severity.PROHIBITED]
    if prohibited:
        grounded = [f for f in prohibited if f.is_grounded]
        if not grounded:
            return VerdictDecision(
                Verdict.NEEDS_REVIEW,
                "prohibited_findings_lost_all_citations",
                rationale(
                    "prohibited_findings_lost_all_citations", lang, count=len(prohibited)
                ),
                0.3,
            )
        return VerdictDecision(
            Verdict.NON_COMPLIANT,
            "grounded_prohibition",
            rationale("grounded_prohibition", lang, issues=issues_of(grounded)),
            _confidence(0.75, grounded, top_score),
        )

    unresolved = [f for f in findings if f.severity is Severity.UNRESOLVED]
    if unresolved:
        return VerdictDecision(
            Verdict.NEEDS_REVIEW,
            "unresolved_findings",
            rationale("unresolved_findings", lang, issues=issues_of(unresolved)),
            0.4,
        )

    conditional = [f for f in findings if f.severity is Severity.CONDITIONAL]
    if conditional:
        return VerdictDecision(
            Verdict.NEEDS_REVIEW,
            "conditional_findings",
            rationale("conditional_findings", lang, issues=issues_of(conditional)),
            0.5,
        )

    permissible = [f for f in findings if f.severity is Severity.PERMISSIBLE]
    grounded = [f for f in permissible if f.is_grounded]
    if not grounded:
        return VerdictDecision(
            Verdict.NEEDS_REVIEW,
            "permissible_but_ungrounded",
            rationale("permissible_but_ungrounded", lang),
            0.35,
        )

    return VerdictDecision(
        Verdict.COMPLIANT,
        "all_findings_permissible",
        rationale("all_findings_permissible", lang, count=len(grounded)),
        _confidence(0.7, grounded, top_score),
    )


def _confidence(base: float, findings: list[Finding], top_score: float) -> float:
    """Blend citation density and retrieval strength into a 0-1 score.

    Deliberately coarse. It signals how much support the verdict has, and is not
    a probability — presenting it as one would overstate what this can know.
    """
    citation_count = sum(len(f.citations) for f in findings)
    citation_bonus = min(citation_count, 4) * 0.04
    retrieval_bonus = max(0.0, min(top_score, 1.0)) * 0.12
    return round(min(base + citation_bonus + retrieval_bonus, 0.97), 3)


def verify_citations(
    findings: list[Finding], retrieved_chunk_ids: set[str]
) -> tuple[list[Finding], list[str]]:
    """Drop citations that point at chunks the retriever never returned.

    A model asked for citations will sometimes invent plausible-looking ones. An
    unverifiable citation is worse than none: it looks like evidence. This is
    the gate that stops fabricated support reaching a reviewer.

    Returns the cleaned findings and the list of rejected chunk IDs.
    """
    rejected: list[str] = []
    cleaned: list[Finding] = []

    for finding in findings:
        kept = []
        for citation in finding.citations:
            if citation.chunk_id in retrieved_chunk_ids:
                kept.append(citation)
            else:
                rejected.append(citation.chunk_id)
        cleaned.append(
            Finding(
                issue=finding.issue,
                severity=finding.severity,
                explanation=finding.explanation,
                citations=kept,
            )
        )

    return cleaned, rejected
