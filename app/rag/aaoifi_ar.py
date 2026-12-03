"""Arabic profile for the AAOIFI Shari'ah Standards extractor.

The Arabic edition (``Shariaah-Standards-ARB.pdf``) shares the English edition's
clause numbering, so the shared state machine in ``aaoifi.py`` parses it once
its pages are turned into the same kind of lines. Getting there takes more work
than in English, because of how this PDF's text layer is drawn:

**Glyphs come out in visual order.** PyMuPDF returns each line right to left as
drawn. For Arabic letters that is reading order, but runs of left-to-right
characters come out reversed: standard 10 extracts as ``٠١`` and page 250 as
``٠٥٢``. Brackets come out mirrored, as ``)أ(`` for ``(أ)``. Each
left-to-right run is reversed back and brackets are swapped.

**Fake bold, slightly offset.** As in English every line is drawn twice, but
here the second pass can sit up to 0.07 pt away and is split into different
spans: one copy carries the clause number and the other doesn't. So
de-duplication happens per glyph, not per span. A glyph repeating the same
character within 0.5 pt is the second pass. Genuinely doubled letters sit at
least 3 pt apart.

**Ordering by glyph centre.** A clause number's last digit and the following
space share a start point (379.84 vs 379.83), so sorting by start point
misplaces the space and yields ``٢/ ٢يحرم``. Glyph centres separate them.

**Presentation forms and decoration.** Text is stored as Arabic Presentation
Forms (U+FExx), which NFKC folds to ordinary letters. Tatweel (kashida) and
stray ``U+FFEF`` are dropped. Diacritics arrive as separate zero-width glyphs
whose position relative to their base letter is unreliable, so they are
dropped too. The standards are written essentially unvowelled, so this loses a
few shadda and tanween marks and nothing that changes a rule. Ornament glyphs
come through as Latin-1 letters (``ăă``) and are removed.

**Markers.** The Arabic edition has no text equivalent of "Statement of the
Standard". The "Adoption" heading and the appendix labels are drawn as vector
graphics. So the normative body begins at each new standard's header. The
table-of-contents and preface pages before it carry no numbered clauses. It
ends at the adoption paragraph or the first appendix title.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import pymupdf

from app.rag.aaoifi import LanguageProfile, extract_chunks, extract_clauses
from app.rag.chunking import Chunk

# "المعيار الشرعي رقم (8) المرابحة" — no colon, unlike the English header.
# Anchored: body text cites other standards with the same words ("ويراعى
# المعيار الشرعي رقم (٨)"), and one such line near the top of a page once
# moved six clauses of standard 30 into standard 8.
STANDARD_RE_AR = re.compile(r"^المعيار الشرعي رقم\s*\((\d+)\)\s*:?\s*(.*?)\s*$")

NON_NORMATIVE_MARKERS_AR = (
    "اعتمد المجلس الشرعي",  # opens the adoption page; its heading is a drawing
    "نبذة تاريخية",  # Appendix (A): drafting history
    "مستند الأحكام الشرعية",  # Appendix (B): juristic basis
)

# A rule opens with a word or a bracket, not with a digit, slash or closing
# bracket left over from a wrapped cross-reference such as "(٥/١/٥/٣)".
CLAUSE_OPENER_AR = re.compile(r"^[\u0621-\u064A\"«(\[]")

LTR_RUN = re.compile(r"[A-Za-z0-9\u0660-\u0669]+(?:[.,][A-Za-z0-9\u0660-\u0669]+)*")
MIRROR = str.maketrans("()[]{}«»", ")(][}{»«")
DROPPED_CHARS = {"\u0640", "\uffef", "\ufffd"}  # tatweel, stray marks
ORNAMENT_RE = re.compile(r"[\u00c0-\u024f]")

# Some pages set no space after a clause number: "٤/١/١مصروفات".
GLUED_NUMBER_RE = re.compile(r"^([\u0660-\u0669]+(?:/[\u0660-\u0669]+)+)(?=[^\s/\u0660-\u0669])")

# A footer page number, which the glyph spacing can split: "٩٧ ٤".
PAGE_NUMBER_RE = re.compile(r"^[\d\s]+$")

# Sections are numbered "٢. عقد السلم:" in most standards and "٤- التظهير:" in
# others. The dash form also numbers list items inside a clause, so a dash line
# counts as a section only when it is short and ends with a colon, as every
# dash heading in the volume does.
SECTION_DOT_RE = re.compile(r"^(\d+)\.\s+(\S.*)$")
SECTION_DASH_RE = re.compile(r"^(\d+)\s*-\s*(\S.*:)$")
SECTION_DASH_MAX_WORDS = 8


def section_match_ar(line: str) -> re.Match[str] | None:
    """Match an Arabic section heading in either numbering style."""
    found = SECTION_DOT_RE.match(line)
    if found:
        return found
    found = SECTION_DASH_RE.match(line)
    if found and len(found.group(2).split()) <= SECTION_DASH_MAX_WORDS:
        return found
    return None


RUNNING_HEADER_AR = "المعايير الشرعية"

DUPLICATE_TOLERANCE_PT = 0.5
DUPLICATE_WINDOW = 12


def _clean(text: str) -> str:
    """Turn one visual-order row of glyphs into logical-order text."""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(
        ch
        for ch in text
        if ch not in DROPPED_CHARS and unicodedata.category(ch) != "Mn"
    )
    text = ORNAMENT_RE.sub("", text).translate(MIRROR)
    text = LTR_RUN.sub(lambda m: m.group(0)[::-1], text)
    text = re.sub(r"\s+", " ", text).strip()
    return GLUED_NUMBER_RE.sub(r"\1 ", text)


def rows_to_lines(glyphs: list[tuple[float, float, str]]) -> list[str]:
    """Rebuild lines from ``(centre_x, baseline_y, char)`` glyphs.

    Separated from PDF access so the de-duplication and ordering rules can be
    tested on synthetic input.
    """
    rows: dict[int, list[tuple[float, int, str, float]]] = defaultdict(list)
    for idx, (x, y, char) in enumerate(glyphs):
        rows[round(y)].append((-x, idx, char, y))

    lines = []
    for y in sorted(rows):
        kept: list[tuple[float, int, str, float]] = []
        for item in sorted(rows[y]):
            neg_x, _, char, gy = item
            if any(
                k[2] == char
                and abs(k[0] - neg_x) < DUPLICATE_TOLERANCE_PT
                and abs(k[3] - gy) < DUPLICATE_TOLERANCE_PT
                for k in kept[-DUPLICATE_WINDOW:]
            ):
                continue  # the fake-bold second pass
            kept.append(item)
        line = _clean("".join(k[2] for k in kept))
        if line and not PAGE_NUMBER_RE.match(line):
            lines.append(line)
    return lines


def page_lines_ar(page: pymupdf.Page) -> list[str]:
    """Extract a page of the Arabic edition as logical-order lines."""
    glyphs = []
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                for ch in span["chars"]:
                    x0, _, x1, _ = ch["bbox"]
                    glyphs.append(((x0 + x1) / 2, ch["origin"][1], ch["c"]))
    lines = rows_to_lines(glyphs)
    if lines and lines[0] == RUNNING_HEADER_AR:
        # Even pages carry the volume title instead of the standard's header.
        # Left in, it is appended to any clause that crosses the page.
        lines = lines[1:]
    return lines


def _join_ar(parts: list[str]) -> str:
    """Join wrapped lines. Arabic is not hyphenated, so a space always fits."""
    return re.sub(r"\s{2,}", " ", " ".join(p.strip() for p in parts if p.strip()))


ARABIC = LanguageProfile(
    lang="ar",
    page_lines=page_lines_ar,
    section_match=section_match_ar,
    standard_re=STANDARD_RE_AR,
    body_start=(),
    non_normative_markers=NON_NORMATIVE_MARKERS_AR,
    clause_opener=lambda text: bool(CLAUSE_OPENER_AR.match(text)),
    join=_join_ar,
    normative_from_header=True,
    header_rows=2,
    min_clause_words=2,
    skip_midpage_headers=False,
)


def extract_chunks_ar(pdf_path: Path, normative_only: bool = True) -> list[Chunk]:
    """Extract the Arabic edition as pipeline chunks, ready to embed."""
    return extract_chunks(pdf_path, normative_only, ARABIC)


def extract_clauses_ar(pdf_path: Path, normative_only: bool = True):
    """Extract the Arabic edition as clauses, for the alignment report."""
    return extract_clauses(pdf_path, normative_only, ARABIC)
