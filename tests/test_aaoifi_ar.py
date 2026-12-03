"""Tests for the AAOIFI extractor: the Arabic profile and the shared state machine.

The licensed PDFs are gitignored, so most tests here run on synthetic input:
- glyph rows for the Arabic line cleaner;
- a blank PDF whose pages a test profile maps to scripted lines, which drives
  the real state machine without the real volume.

The tests at the bottom use the real PDFs and skip when they are absent.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

pymupdf = pytest.importorskip("pymupdf")  # ingest-only dependency

from app.rag.aaoifi import ENGLISH, extract_chunks, extract_clauses, extract_standards  # noqa: E402
from app.rag.aaoifi_ar import (  # noqa: E402
    ARABIC,
    STANDARD_RE_AR,
    _clean,
    rows_to_lines,
    section_match_ar,
)
from app.rag.ingest import AAOIFI_PDF, AAOIFI_PDF_AR  # noqa: E402

# --- line cleaner ----------------------------------------------------------


def _glyphs(text: str, y: float = 100.0, start_x: float = 400.0, step: float = 5.0):
    """Lay ``text`` out right to left, one glyph per ``step`` points."""
    return [(start_x - i * step, y, ch) for i, ch in enumerate(text)]


def test_fake_bold_second_pass_is_dropped() -> None:
    first = _glyphs("يحرم الربا")
    # The second pass sits a few hundredths of a point away, as in the volume.
    second = [(x + 0.03, y + 0.01, ch) for x, y, ch in first]
    assert rows_to_lines(first + second) == ["يحرم الربا"]


def test_genuinely_doubled_letters_survive() -> None:
    # "تتفق" has two ت glyphs, but they sit a full glyph apart.
    assert rows_to_lines(_glyphs("تتفق")) == ["تتفق"]


def test_glyphs_are_ordered_by_position_not_stream_order() -> None:
    glyphs = _glyphs("أن يتم القبض")
    assert rows_to_lines(list(reversed(glyphs))) == ["أن يتم القبض"]


def test_rows_split_by_baseline() -> None:
    lines = rows_to_lines(_glyphs("الأول", y=100) + _glyphs("الثاني", y=130))
    assert lines == ["الأول", "الثاني"]


def test_multi_digit_runs_are_reversed_back() -> None:
    # Visual order gives standard 10 as "٠١" and clause 2/10 as "٢/٠١".
    assert _clean("رقم )٠١(") == "رقم (١٠)"
    assert _clean("٢/٠١ يجوز") == "٢/١٠ يجوز"
    # Single digits and slashes keep their order: 2/1/3 stays 2/1/3.
    assert _clean("٢/١/٣ ألا") == "٢/١/٣ ألا"


def test_brackets_are_mirrored_back() -> None:
    assert _clean(")مثل المرابحة(") == "(مثل المرابحة)"


def test_presentation_forms_tatweel_and_diacritics_are_normalised() -> None:
    # Presentation forms (U+FExx) as the PDF stores them, with tatweel and shadda.
    raw = "ﺍﻟﻤﻌﺎﻳﻴﺮ ﺍﻟﺸــﺮﻋﻴﺔ ألَّا"
    assert _clean(raw) == "المعايير الشرعية ألا"


def test_glued_clause_number_gets_its_space() -> None:
    assert _clean("٤/١/١مصروفات التسليم") == "٤/١/١ مصروفات التسليم"


def test_ornament_glyphs_and_page_numbers_are_dropped() -> None:
    lines = rows_to_lines(_glyphs("ăă", y=100) + _glyphs("٩٧ ٤", y=640) + _glyphs("نص", y=300))
    assert lines == ["نص"]


def test_header_regex_is_anchored() -> None:
    assert STANDARD_RE_AR.search("المعيار الشرعي رقم (١٠) السلم والسلم الموازي")
    # A body line citing another standard must not switch the current standard.
    assert not STANDARD_RE_AR.search("أو مرابحة ويراعى المعيار الشرعي رقم (٨) بشأن المرابحة")


def test_section_headings_in_both_numbering_styles() -> None:
    assert section_match_ar("٢. عقد السلم:").group(2) == "عقد السلم:"
    assert section_match_ar("٤- التظهير:").group(2) == "التظهير:"
    # A dash list item inside a clause is not a section.
    assert section_match_ar("١- إذا أودع في حساب العميل مبلغ من المال مباشرة") is None


# --- shared state machine, on scripted pages -------------------------------


def _scripted_pdf(tmp_path: Path, pages: list[list[str]], profile):
    """A blank PDF plus a profile that reads ``pages`` instead of the PDF."""
    doc = pymupdf.open()
    for _ in pages:
        doc.new_page()
    path = tmp_path / "scripted.pdf"
    doc.save(str(path))
    doc.close()
    return path, replace(profile, page_lines=lambda page: list(pages[page.number]))


ARABIC_PAGES = [
    # Table of contents and preface: before any header, so ignored.
    ["رقم الصفحة", "نص المعيار .......... ٥٥"],
    [
        "المعيار الشرعي رقم (٨) المرابحة",
        "١. نطاق المعيار:",
        "يتناول هذا المعيار المرابحة.",
        "٢. الإجراءات التي تسبق عقد المرابحة:",
        "٢/١ إبداء العميل رغبته في تملك السلعة:",
        "٢/١/١ للمؤسسة أن تشتري السلعة بناء على طلب العميل",
        "إذا كان ذلك وفق الضوابط.",
        "٢/١/٢ يجوز للعميل أن يحدد مصدر السلعة.",
    ],
    [
        "٢/١/٣ لا يجوز إجراء المرابحة المؤجلة في الذهب. (ينظر البند",
        "٢/١/١).",
        "اعتمد المجلس الشرعي معيار المرابحة في اجتماعه.",
        "٢/٩ بند في الملحق لا يدخل.",
    ],
    [
        "المعيار الشرعي رقم (١٠) السلم",
        "٢. عقد السلم:",
        "٢/١ باتفاق الطرفين",
    ],
]


def test_arabic_state_machine_builds_clauses_with_lineage(tmp_path: Path) -> None:
    path, profile = _scripted_pdf(tmp_path, ARABIC_PAGES, ARABIC)
    clauses = extract_clauses(path, profile=profile)
    ids = [c.clause_id for c in clauses]

    # 2/1 is a heading (2/1/1 sits beneath it); the appendix clause 2/9 is out.
    assert ids == ["SS-08/2/1/1", "SS-08/2/1/2", "SS-08/2/1/3", "SS-10/2/1"]

    first = clauses[0]
    assert first.text == "للمؤسسة أن تشتري السلعة بناء على طلب العميل إذا كان ذلك وفق الضوابط."
    assert first.lang == "ar"
    assert first.breadcrumb() == (
        "المعيار الشرعي رقم (8) المرابحة > ٢. الإجراءات التي تسبق عقد المرابحة:"
        " > 2/1 إبداء العميل رغبته في تملك السلعة: > البند 2/1/1"
    )
    assert first.citation == "المعيار الشرعي رقم (8) (المرابحة)، البند 2/1/1"

    # A wrapped cross-reference continues the clause rather than opening one.
    assert clauses[2].text.endswith("(ينظر البند ٢/١/١).")
    # Arabic is terse: a two-word rule is a rule, not a fragment.
    assert clauses[3].text == "باتفاق الطرفين"


def test_arabic_chunks_carry_language_standard_and_page(tmp_path: Path) -> None:
    path, profile = _scripted_pdf(tmp_path, ARABIC_PAGES, ARABIC)
    chunk = extract_chunks(path, profile=profile)[0]
    assert chunk.lang == "ar"
    assert chunk.standard_no == 8
    assert chunk.page == 2  # 1-based
    assert chunk.chunk_id == "SS-08/2/1/1"


def test_english_profile_on_scripted_pages(tmp_path: Path) -> None:
    pages = [
        [
            "Shari’ah Standard No. (8): Murabahah",
            "Statement of the Standard",
            "2. Procedures Prior to the Contract",
            "2/1 The customer’s expression of his wish",
            "2/1/1 The Institution may purchase an item on the customer's request.",
            "2/1/2 ’Arboun (Earnest Money) may be taken from the customer here.",
            "Appendix (A)",
            "2/9 A drafting note that is not a rule at all here.",
        ]
    ]
    path, profile = _scripted_pdf(tmp_path, pages, ENGLISH)
    ids = [c.clause_id for c in extract_clauses(path, profile=profile)]
    # ’Arboun opens a clause rather than continuing the one before it. (The
    # glued "10/2/1When" fix lives in page_lines; the volume snapshot covers it.)
    assert ids == ["SS-08/2/1/1", "SS-08/2/1/2"]


# --- real volumes ------------------------------------------------------------

needs_en = pytest.mark.skipif(not AAOIFI_PDF.exists(), reason="English AAOIFI PDF not present")
needs_ar = pytest.mark.skipif(not AAOIFI_PDF_AR.exists(), reason="Arabic AAOIFI PDF not present")


@pytest.fixture(scope="module")
def arabic_chunks():
    from app.rag.aaoifi_ar import extract_chunks_ar

    return extract_chunks_ar(AAOIFI_PDF_AR)


@needs_en
def test_english_volume_snapshot() -> None:
    chunks = extract_chunks(AAOIFI_PDF)
    assert len(chunks) == 1978
    assert len({c.doc_id for c in chunks}) == 54
    assert all(c.lang == "en" and c.standard_no for c in chunks)
    assert {"SS-08/2/1/1", "SS-53/2/3", "SS-22/10/2/1"} <= {c.chunk_id for c in chunks}


@needs_ar
def test_arabic_volume_extracts_cleanly(arabic_chunks) -> None:
    assert len(arabic_chunks) > 2000
    assert len({c.doc_id for c in arabic_chunks}) == 58
    assert len({c.chunk_id for c in arabic_chunks}) == len(arabic_chunks)
    for c in arabic_chunks:
        assert c.lang == "ar"
        assert c.chunk_id.isascii(), c.chunk_id
        assert "�" not in c.text and "￯" not in c.text
    # The even-page running header must not leak into clause text.
    leaked = [c for c in arabic_chunks if c.text.endswith("المعايير الشرعية")]
    assert not leaked


@needs_en
@needs_ar
def test_editions_align(arabic_chunks) -> None:
    from collections import defaultdict

    def by_standard(chunks):
        out = defaultdict(set)
        for c in chunks:
            out[c.standard_no].add(c.chunk_id)
        return out

    en = by_standard(extract_chunks(AAOIFI_PDF))
    ar = by_standard(arabic_chunks)
    shared = set(en) & set(ar)
    matched = sum(len(en[n] & ar[n]) for n in shared)
    union = sum(len(en[n] | ar[n]) for n in shared)
    # See scripts/align_editions.py for why the editions differ at all.
    assert matched / union >= 0.93


def test_standards_parse_without_header_is_empty(tmp_path: Path) -> None:
    path, profile = _scripted_pdf(tmp_path, [["نص بلا ترويسة", "٢/١ لا شيء هنا"]], ARABIC)
    assert extract_standards(path, profile) == []
