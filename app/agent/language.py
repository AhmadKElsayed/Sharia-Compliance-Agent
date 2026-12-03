"""Which language a question is in, and the per-language text the agent needs.

The agent answers in the language it was asked in and searches only that
edition of the standards. Arabic questions search Arabic clauses, English
questions English ones. Detection is a script count, not an LLM call: it is
deterministic, free, and runs before anything else needs the answer.
"""

from __future__ import annotations

import re

EN = "en"
AR = "ar"
SUPPORTED = (EN, AR)

# A question counts as Arabic when at least this share of its letters are
# Arabic. A third tolerates the Latin terms an Arabic question often carries
# ("هل يجوز ربط الربح بمؤشر LIBOR؟") while an English question quoting an
# Arabic term ("is a hamish jiddiyyah (هامش جدية) refundable?") stays English.
ARABIC_SHARE = 0.3

_ARABIC_LETTER = re.compile(r"[\u0621-\u064a\u0671-\u06d3]")
_LETTER = re.compile(r"[^\W\d_]")

NAMES = {EN: "English", AR: "Arabic"}


def detect(text: str) -> str:
    """Return ``"ar"`` or ``"en"`` for a question."""
    letters = len(_LETTER.findall(text))
    if not letters:
        return EN
    arabic = len(_ARABIC_LETTER.findall(text))
    return AR if arabic / letters >= ARABIC_SHARE else EN


def normalise(lang: str | None) -> str | None:
    """A supported language code, or None for anything else."""
    if not lang:
        return None
    code = lang.strip().lower()[:2]
    return code if code in SUPPORTED else None


# --- retrieval planning templates --------------------------------------------
# Sub-queries are searched against one edition only, so they must be written in
# that edition's language: an English template around an Arabic feature would
# embed as a mixed-language query and match neither edition well.

CONCEPT_TEMPLATE = {
    EN: "{text} in {product}",
    AR: "{text} في {product}",
}

DEFAULT_PRODUCT = {
    EN: "financial product",
    AR: "منتج مالي",
}

BROADENED_QUERIES = {
    EN: (
        "{product} compliance assessment criteria",
        "prohibited features in Islamic financial products",
        "permissible alternative structures",
    ),
    AR: (
        "الضوابط الشرعية لـ{product}",
        "المحظورات الشرعية في المنتجات المالية الإسلامية",
        "البدائل الشرعية الجائزة للمنتج",
    ),
}
