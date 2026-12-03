"""Language handling: detection, Arabic retrieval planning, and the edition filter.

Arabic questions must be searched only against the Arabic edition, with
Arabic sub-queries; English questions behave exactly as before. These tests
run on the in-memory store with the hashing embedder, so no network is needed.
"""

from __future__ import annotations

import pytest

from app.agent import language
from app.agent.nodes import AgentDeps, plan_retrieval, query_lang, retrieve
from app.rag.chunking import Chunk
from app.rag.embedder import HashingEmbedder
from app.rag.store import InMemoryStore
from evals.golden_set import GOLDEN_SET
from evals.golden_set_ar import ARABIC_QUERIES, GOLDEN_SET_AR, OUT_OF_SCOPE_AR


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Can we charge a late payment penalty on a Murabaha?", "en"),
        ("هل يجوز فرض غرامة تأخير على عميل المرابحة؟", "ar"),
        # Latin terms inside an Arabic question do not flip it to English.
        ("هل يجوز ربط الربح بمؤشر LIBOR في التمويل؟", "ar"),
        # An Arabic term quoted in an English question does not flip it to Arabic.
        ("Is a hamish jiddiyyah (هامش جدية) refundable to the customer?", "en"),
        ("", "en"),
        ("2/1/1 ٢٠٢٤", "en"),
    ],
)
def test_detect(text: str, expected: str) -> None:
    assert language.detect(text) == expected


def test_normalise_accepts_locale_tags_and_rejects_the_rest() -> None:
    assert language.normalise("ar-SA") == "ar"
    assert language.normalise("EN") == "en"
    assert language.normalise("fr") is None
    assert language.normalise(None) is None


def test_explicit_lang_wins_over_detection() -> None:
    state = {"query": "هل يجوز التورق؟", "lang": "en"}
    assert query_lang(state) == "en"


def test_lang_is_detected_once_and_kept() -> None:
    state = {"query": "هل يجوز التورق المصرفي المنظم؟"}
    assert query_lang(state) == "ar"
    assert state["lang"] == "ar"


def test_arabic_sub_queries_use_arabic_templates() -> None:
    state = {
        "query": "هل يجوز فرض غرامة تأخير على عميل المرابحة؟",
        "product_type": "المرابحة",
        "features": ["غرامة تأخير تعود للمصرف"],
        "concepts": ["الربا", "غرامة التأخير"],
        "node_path": [],
    }
    plan_retrieval(state, AgentDeps(llm=None, embedder=None, store=None))
    assert "غرامة التأخير في المرابحة" in state["sub_queries"]
    assert not any(" in " in q for q in state["sub_queries"])


def test_broadened_arabic_round_stays_arabic() -> None:
    state = {
        "query": "هل يجوز فرض غرامة تأخير على عميل المرابحة؟",
        "product_type": "المرابحة",
        "retrieval_round": 1,
        "node_path": [],
    }
    plan_retrieval(state, AgentDeps(llm=None, embedder=None, store=None))
    assert state["broadened"] is True
    assert all(language.detect(q) == "ar" for q in state["sub_queries"])


def test_english_round_one_is_unchanged() -> None:
    state = {
        "query": "Can we charge a late fee on a Murabaha?",
        "product_type": "Murabaha",
        "features": ["late fee retained as income"],
        "concepts": ["riba"],
        "node_path": [],
    }
    plan_retrieval(state, AgentDeps(llm=None, embedder=None, store=None))
    assert state["sub_queries"] == [
        "Can we charge a late fee on a Murabaha?",
        "Murabaha late fee retained as income",
        "riba in Murabaha",
    ]


def _clause(chunk_id: str, lang: str, text: str) -> Chunk:
    return Chunk(
        chunk_id=chunk_id,
        doc_id=chunk_id.split("/")[0],
        title="",
        topic="",
        heading="",
        sections=[chunk_id.split("/", 1)[1]],
        text=text,
        lang=lang,
    )


@pytest.fixture()
def bilingual_deps() -> AgentDeps:
    clauses = [
        _clause("SS-03/2/1", "en", "a late payment penalty may not be retained by the institution"),
        _clause("SS-03/2/1", "ar", "لا يجوز أن تعود غرامة التأخير في السداد إلى المؤسسة"),
        _clause("SS-09/5/1", "en", "the lessee bears maintenance of the leased asset"),
        _clause("SS-09/5/1", "ar", "يتحمل المستأجر الصيانة التشغيلية للعين المؤجرة"),
    ]
    embedder = HashingEmbedder(dim=256)
    store = InMemoryStore()
    store.ensure_collection(embedder.dim)
    store.upsert(clauses, embedder.embed_documents([c.embedding_text() for c in clauses]))
    return AgentDeps(llm=None, embedder=embedder, store=store, top_k=5)


def test_arabic_question_retrieves_only_arabic_clauses(bilingual_deps: AgentDeps) -> None:
    state = {"query": "هل يجوز أن تعود غرامة التأخير في السداد إلى المصرف؟", "node_path": []}
    plan_retrieval(state, bilingual_deps)
    retrieve(state, bilingual_deps)
    assert {h.lang for h in state["hits"]} == {"ar"}
    assert state["hits"][0].chunk_id == "SS-03/2/1"


def test_english_question_retrieves_only_english_clauses(bilingual_deps: AgentDeps) -> None:
    state = {"query": "may a late payment penalty be retained by the bank", "node_path": []}
    plan_retrieval(state, bilingual_deps)
    retrieve(state, bilingual_deps)
    assert {h.lang for h in state["hits"]} == {"en"}


# --- the Arabic golden set stays in step with the English one -----------------


def test_every_english_case_has_an_arabic_twin() -> None:
    assert len(GOLDEN_SET_AR) == len(GOLDEN_SET)
    assert set(ARABIC_QUERIES) == {c.query for c in GOLDEN_SET}, (
        "an English case was added or reworded without its Arabic version"
    )


def test_arabic_cases_inherit_expectations_and_detect_as_arabic() -> None:
    for en, ar in zip(GOLDEN_SET, GOLDEN_SET_AR, strict=True):
        assert (ar.expected, ar.kind) == (en.expected, en.kind)
        assert language.detect(ar.query) == "ar", ar.query
    assert all(language.detect(q) == "ar" for q in OUT_OF_SCOPE_AR)


# --- the whole graph, asked in Arabic -------------------------------------


def test_arabic_question_runs_end_to_end_in_arabic(bilingual_deps: AgentDeps) -> None:
    from types import SimpleNamespace

    from app.agent.graph import build_graph, initial_state

    class Scripted:
        def __init__(self) -> None:
            self.users: list[str] = []
            self.payloads = [
                {
                    "intent": "ASSESSMENT",
                    "in_scope": True,
                    "product_type": "المرابحة",
                    "summary": "غرامة تأخير تعود إلى المصرف",
                    "features": ["غرامة تأخير تعود إلى المصرف"],
                    "concepts": ["غرامة التأخير"],
                },
                {
                    "findings": [
                        {
                            "issue": "غرامة التأخير",
                            "severity": "PROHIBITED",
                            "explanation": "لا يجوز أن تعود الغرامة إلى المؤسسة.",
                            "citations": [
                                {"chunk_id": "SS-03/2/1", "quote": "لا يجوز أن تعود غرامة التأخير"}
                            ],
                        }
                    ],
                    "summary": "المقترح غير متوافق.",
                },
            ]

        def complete_json(self, system: str, user: str, max_tokens: int = 2048):  # noqa: ANN201
            self.users.append(user)
            payload = self.payloads.pop(0)
            response = SimpleNamespace(to_log=lambda include_content: {"model": "stub"})
            return payload, response

    llm = Scripted()
    bilingual_deps.llm = llm
    bilingual_deps.score_threshold = 0.05
    state = build_graph(bilingual_deps).invoke(
        initial_state("هل يجوز أن تعود غرامة التأخير في السداد إلى المصرف؟", "t-ar")
    )

    assert state["lang"] == "ar"
    assert {h.lang for h in state["hits"]} == {"ar"}
    assert llm.users[1].startswith("RESPONSE LANGUAGE: Arabic")
    assert state["decision"].rule == "grounded_prohibition"
    assert state["decision"].rationale == "محظور بموجب: غرامة التأخير."


# --- the Arabic verdict set inherits its expectations ------------------------


def test_arabic_verdict_cases_mirror_english_cases() -> None:
    from evals.verdict_set import VERDICT_SET
    from evals.verdict_set_ar import ARABIC_QUERIES as VERDICT_QUERIES_AR
    from evals.verdict_set_ar import VERDICT_SET_AR

    english = {c.query: c for c in VERDICT_SET}
    assert set(VERDICT_QUERIES_AR) <= set(english), (
        "an English verdict case was reworded without updating its Arabic version"
    )
    assert {c.stratum for c in VERDICT_SET_AR} == {c.stratum for c in VERDICT_SET}
    for en_query, ar in zip(VERDICT_QUERIES_AR, VERDICT_SET_AR, strict=True):
        en = english[en_query]
        assert (ar.accept, ar.stratum, ar.must_cite) == (en.accept, en.stratum, en.must_cite)
        assert language.detect(ar.query) == "ar", ar.query


# --- the coverage threshold follows the question's language -------------------


def test_each_language_uses_its_own_coverage_threshold() -> None:
    from app.agent.nodes import decide_verdict, should_broaden

    deps = AgentDeps(
        llm=None, embedder=None, store=None,
        score_threshold=0.56, score_thresholds={"en": 0.56, "ar": 0.44},
    )
    # 0.50 is weak for an English question and adequate for an Arabic one.
    for lang, expected_route, expected_rule in (
        ("en", "plan_retrieval", "insufficient_corpus_coverage"),
        ("ar", "assess", "no_findings"),
    ):
        state = {"query": "q", "lang": lang, "top_score": 0.50, "retrieval_round": 1,
                 "findings": [], "node_path": []}
        assert should_broaden(state, deps) == expected_route, lang
        decide_verdict(state, deps)
        assert state["decision"].rule == expected_rule, lang


def test_unlisted_language_falls_back_to_the_default_threshold() -> None:
    deps = AgentDeps(llm=None, embedder=None, store=None, score_threshold=0.5,
                     score_thresholds={"ar": 0.4})
    assert deps.threshold_for("en") == 0.5
    assert deps.threshold_for("ar") == 0.4


def test_settings_expose_a_threshold_per_language() -> None:
    from app.config import Settings

    s = Settings(retrieval_score_threshold=0.6, retrieval_score_threshold_ar=0.45)
    assert s.score_thresholds() == {"en": 0.6, "ar": 0.45}


def test_out_of_scope_sets_match_across_languages() -> None:
    from evals.golden_set import OUT_OF_SCOPE

    assert len(OUT_OF_SCOPE_AR) == len(OUT_OF_SCOPE)
