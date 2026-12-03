"""Contract tests for the vector store and the offline embedder.

These run against ``InMemoryStore`` so the default suite needs no credentials.
``QdrantStore`` implements the same protocol; the live smoke test in
``test_live_smoke.py`` exercises it against the real cluster.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from qdrant_client.http.exceptions import ResponseHandlingException

from app.rag.chunking import Chunk, chunk_documents
from app.rag.pdf_loader import load_pdf_corpus
from app.rag.embedder import Embedder, HashingEmbedder, OpenRouterEmbedder
from app.rag.store import (
    UPSERT_ATTEMPTS,
    InMemoryStore,
    QdrantStore,
    SearchHit,
    VectorStore,
)

CORPUS_DIR = Path(__file__).resolve().parents[1] / "corpus" / "demo"


@pytest.fixture(scope="module")
def embedder() -> HashingEmbedder:
    return HashingEmbedder(dim=256)


@pytest.fixture()
def populated(embedder: HashingEmbedder) -> InMemoryStore:
    store = InMemoryStore()
    store.ensure_collection(embedder.dim)
    chunks = chunk_documents(load_pdf_corpus(CORPUS_DIR))
    store.upsert(chunks, embedder.embed_documents([c.embedding_text() for c in chunks]))
    return store


# --- protocol conformance ------------------------------------------------


def test_both_stores_satisfy_the_protocol() -> None:
    assert isinstance(InMemoryStore(), VectorStore)
    assert issubclass(QdrantStore, VectorStore.__mro__[0]) or hasattr(
        QdrantStore, "search"
    )
    for method in ("ensure_collection", "upsert", "search", "count", "ping"):
        assert callable(getattr(QdrantStore, method))


def test_both_embedders_satisfy_the_protocol() -> None:
    assert isinstance(HashingEmbedder(), Embedder)
    for method in ("embed_documents", "embed_query"):
        assert callable(getattr(OpenRouterEmbedder, method))


# --- embedder ------------------------------------------------------------


def test_hashing_embedder_is_deterministic(embedder: HashingEmbedder) -> None:
    assert embedder.embed_query("riba") == embedder.embed_query("riba")


def test_hashing_embedder_returns_unit_vectors(embedder: HashingEmbedder) -> None:
    vec = embedder.embed_query("guaranteed fixed return on a deposit")
    assert pytest.approx(sum(v * v for v in vec), abs=1e-9) == 1.0


def test_hashing_embedder_handles_empty_text(embedder: HashingEmbedder) -> None:
    vec = embedder.embed_query("!!!")
    assert len(vec) == embedder.dim
    assert pytest.approx(sum(v * v for v in vec), abs=1e-9) == 1.0


def test_hashing_embedder_captures_lexical_similarity(
    embedder: HashingEmbedder,
) -> None:
    def cos(a: str, b: str) -> float:
        va, vb = embedder.embed_query(a), embedder.embed_query(b)
        return sum(x * y for x, y in zip(va, vb, strict=True))

    related = cos("guaranteed fixed return deposit", "fixed return guaranteed deposit")
    unrelated = cos("guaranteed fixed return deposit", "leasing maintenance obligations")
    assert related > unrelated


def test_openrouter_embedder_rejects_missing_key() -> None:
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        OpenRouterEmbedder(api_key="", model="m", dim=1536)


# --- store contract ------------------------------------------------------


def test_upsert_stores_every_chunk(populated: InMemoryStore) -> None:
    assert populated.count() == len(chunk_documents(load_pdf_corpus(CORPUS_DIR)))


def test_upsert_is_idempotent(embedder: HashingEmbedder, populated: InMemoryStore) -> None:
    before = populated.count()
    chunks = chunk_documents(load_pdf_corpus(CORPUS_DIR))
    populated.upsert(chunks, embedder.embed_documents([c.embedding_text() for c in chunks]))
    assert populated.count() == before, "re-ingesting must not duplicate points"


def test_upsert_rejects_mismatched_counts(populated: InMemoryStore) -> None:
    chunks = chunk_documents(load_pdf_corpus(CORPUS_DIR))
    with pytest.raises(ValueError, match="mismatch"):
        populated.upsert(chunks, [[0.0] * 256])


class _FlakyClient:
    """Records upserted batches, failing the first ``failures`` calls."""

    def __init__(self, failures: int) -> None:
        self.failures = failures
        self.calls = 0
        self.batches: list[int] = []

    def upsert(self, collection_name: str, points: list, wait: bool) -> None:
        self.calls += 1
        if self.calls <= self.failures:
            raise ResponseHandlingException(TimeoutError("write timed out"))
        self.batches.append(len(points))


def _qdrant_with(client: _FlakyClient) -> QdrantStore:
    return QdrantStore(url="", api_key="", collection="c", client=client)


def _chunks_and_vectors() -> tuple[list, list[list[float]]]:
    chunks = chunk_documents(load_pdf_corpus(CORPUS_DIR))
    return chunks, [[0.0] * 8 for _ in chunks]


def test_qdrant_upsert_retries_a_stalled_batch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.rag.store.time.sleep", lambda _: None)
    client = _FlakyClient(failures=2)
    chunks, vectors = _chunks_and_vectors()

    assert _qdrant_with(client).upsert(chunks, vectors) == len(chunks)
    assert sum(client.batches) == len(chunks), "a retried batch must not be lost"


def test_qdrant_upsert_gives_up_after_the_last_attempt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.rag.store.time.sleep", lambda _: None)
    client = _FlakyClient(failures=UPSERT_ATTEMPTS)
    chunks, vectors = _chunks_and_vectors()

    with pytest.raises(ResponseHandlingException):
        _qdrant_with(client).upsert(chunks, vectors)
    assert client.calls == UPSERT_ATTEMPTS


def test_ensure_collection_rejects_dimension_change(populated: InMemoryStore) -> None:
    with pytest.raises(RuntimeError, match="dim"):
        populated.ensure_collection(1536)


def test_recreate_clears_the_store(populated: InMemoryStore) -> None:
    populated.ensure_collection(256, recreate=True)
    assert populated.count() == 0


def test_search_respects_top_k(embedder: HashingEmbedder, populated: InMemoryStore) -> None:
    hits = populated.search(embedder.embed_query("riba"), top_k=3)
    assert len(hits) == 3


def test_search_returns_descending_scores(
    embedder: HashingEmbedder, populated: InMemoryStore
) -> None:
    hits = populated.search(embedder.embed_query("murabaha ownership"), top_k=5)
    assert [h.score for h in hits] == sorted((h.score for h in hits), reverse=True)


def test_search_threshold_filters(
    embedder: HashingEmbedder, populated: InMemoryStore
) -> None:
    query = embedder.embed_query("ijarah maintenance")
    assert populated.search(query, top_k=10, score_threshold=0.99) == []


def test_hits_are_directly_citable(
    embedder: HashingEmbedder, populated: InMemoryStore
) -> None:
    hit = populated.search(embedder.embed_query("riba deposit"), top_k=1)[0]
    assert isinstance(hit, SearchHit)
    assert hit.doc_id.startswith("SFS-")
    assert hit.citation.startswith(hit.doc_id)
    assert hit.text, "a hit must carry its own text; the container ships no corpus"
    assert hit.to_log()["citation"] == hit.citation


def test_empty_store_searches_cleanly() -> None:
    store = InMemoryStore()
    store.ensure_collection(8)
    assert store.search([0.0] * 8, top_k=5) == []
    assert store.count() == 0
    assert store.ping() is True


# --- retrieval quality (offline proxy) -----------------------------------


@pytest.mark.parametrize(
    ("query", "expected_doc"),
    [
        ("guaranteed fixed return on a savings deposit", "SFS-001"),
        ("cost plus sale ownership disclosure", "SFS-002"),
        ("lease maintenance and risk of loss", "SFS-003"),
        ("gambling speculation and conventional insurance", "SFS-004"),
        ("profit sharing ratio and loss attribution", "SFS-005"),
        ("debt ratio screening threshold for a fund", "SFS-006"),
    ],
)
def test_golden_queries_retrieve_the_right_document(
    embedder: HashingEmbedder, populated: InMemoryStore, query: str, expected_doc: str
) -> None:
    """Lexical proxy for retrieval quality.

    The hashing embedder is not semantic, so this guards chunking and plumbing
    rather than embedding quality; the live smoke test covers the real model.
    """
    hits = populated.search(embedder.embed_query(query), top_k=3)
    assert expected_doc in {h.doc_id for h in hits}, (
        f"{query!r} retrieved {[h.citation for h in hits]}"
    )


# --- two editions in one collection --------------------------------------


def _clause(chunk_id: str, lang: str, text: str, standard_no: int = 8) -> Chunk:
    return Chunk(
        chunk_id=chunk_id,
        doc_id=chunk_id.split("/")[0],
        title="",
        topic="",
        heading="",
        sections=[chunk_id.split("/", 1)[1]],
        text=text,
        lang=lang,
        standard_no=standard_no,
        page=12,
    )


BILINGUAL = [
    _clause("SS-08/2/1/1", "en", "The institution may purchase the commodity before selling it"),
    _clause("SS-08/2/1/1", "ar", "يجوز للمؤسسة شراء السلعة قبل بيعها مرابحة للعميل"),
    _clause("SS-01/2/1/1", "en", "Both parties must take possession before dispersing", 1),
    _clause("SS-01/2/1/1", "ar", "أن يتم التقابض قبل تفرق العاقدين في بيع العملات", 1),
]


@pytest.fixture()
def bilingual(embedder: HashingEmbedder) -> InMemoryStore:
    store = InMemoryStore()
    store.ensure_collection(embedder.dim)
    store.upsert(BILINGUAL, embedder.embed_documents([c.embedding_text() for c in BILINGUAL]))
    return store


def test_editions_sharing_a_clause_id_get_distinct_points(bilingual: InMemoryStore) -> None:
    assert bilingual.count() == len(BILINGUAL), "an Arabic clause must not overwrite its English twin"


def test_english_point_ids_are_unchanged_by_the_language_key() -> None:
    import uuid

    from app.rag.chunking import CHUNK_NAMESPACE

    en, ar = BILINGUAL[0], BILINGUAL[1]
    assert en.point_id() == str(uuid.uuid5(CHUNK_NAMESPACE, "SS-08/2/1/1"))
    assert ar.point_id() != en.point_id()


def test_search_can_be_restricted_to_one_language(
    embedder: HashingEmbedder, bilingual: InMemoryStore
) -> None:
    query = embedder.embed_query("التقابض قبل تفرق العاقدين")
    arabic = bilingual.search(query, top_k=10, lang="ar")
    assert {h.lang for h in arabic} == {"ar"}
    assert arabic[0].chunk_id == "SS-01/2/1/1"
    assert {h.lang for h in bilingual.search(query, top_k=10, lang="en")} == {"en"}
    assert len(bilingual.search(query, top_k=10)) == len(BILINGUAL)


def test_hashing_embedder_tokenises_arabic(embedder: HashingEmbedder) -> None:
    a = embedder.embed_query("بيع المرابحة للآمر بالشراء")
    b = embedder.embed_query("المرابحة للآمر بالشراء")
    c = embedder.embed_query("الإجارة المنتهية بالتمليك")
    sim = lambda x, y: sum(p * q for p, q in zip(x, y, strict=True))  # noqa: E731
    assert sim(a, b) > sim(a, c)


class _RecordingClient:
    """Enough of QdrantClient to watch collection setup and search."""

    def __init__(self, exists: bool = False, indexed: tuple[str, ...] = ()) -> None:
        self.exists = exists
        self.indexed = set(indexed)
        self.created_indexes: list[str] = []
        self.query_filter = "unset"

    def collection_exists(self, name: str) -> bool:
        return self.exists

    def create_collection(self, collection_name: str, vectors_config) -> None:  # noqa: ANN001
        self.exists = True

    def get_collection(self, name: str):  # noqa: ANN201
        from types import SimpleNamespace

        return SimpleNamespace(
            config=SimpleNamespace(params=SimpleNamespace(vectors=SimpleNamespace(size=8))),
            payload_schema={f: object() for f in self.indexed},
        )

    def create_payload_index(self, collection_name, field_name, field_schema, wait):  # noqa: ANN001
        self.created_indexes.append(field_name)
        self.indexed.add(field_name)

    def query_points(self, **kwargs):  # noqa: ANN003, ANN201
        from types import SimpleNamespace

        self.query_filter = kwargs.get("query_filter")
        return SimpleNamespace(points=[])


def test_new_collection_gets_payload_indexes() -> None:
    client = _RecordingClient()
    QdrantStore(url="", api_key="", collection="c", client=client).ensure_collection(8)
    assert sorted(client.created_indexes) == ["lang", "standard_no"]


def test_existing_collection_gains_only_missing_indexes() -> None:
    client = _RecordingClient(exists=True, indexed=("lang",))
    QdrantStore(url="", api_key="", collection="c", client=client).ensure_collection(8)
    assert client.created_indexes == ["standard_no"]


def test_qdrant_search_filters_on_lang_only_when_asked() -> None:
    client = _RecordingClient(exists=True)
    store = QdrantStore(url="", api_key="", collection="c", client=client)

    store.search([0.0] * 8, top_k=3)
    assert client.query_filter is None

    store.search([0.0] * 8, top_k=3, lang="ar")
    condition = client.query_filter.must[0]
    assert condition.key == "lang" and condition.match.value == "ar"


def test_payload_carries_standard_and_page() -> None:
    from app.rag.store import _payload

    payload = _payload(BILINGUAL[1])
    assert payload["lang"] == "ar"
    assert payload["standard_no"] == 8
    assert payload["page"] == 12


def test_hits_from_pre_arabic_points_default_to_english() -> None:
    from app.rag.store import _hit

    assert _hit({"chunk_id": "SS-08/2/1/1"}, 0.5).lang == "en"


class _FakeEmbeddings:
    def __init__(self) -> None:
        self.inputs: list[list[str]] = []

    def create(self, model: str, input: list[str]):  # noqa: A002, ANN201
        from types import SimpleNamespace

        self.inputs.append(list(input))
        return SimpleNamespace(
            data=[SimpleNamespace(index=i, embedding=[0.0] * 4) for i in range(len(input))]
        )


def _embedder_with(instruction: str) -> tuple[OpenRouterEmbedder, _FakeEmbeddings]:
    from types import SimpleNamespace

    embedder = OpenRouterEmbedder(api_key="k", model="m", dim=4, query_instruction=instruction)
    fake = _FakeEmbeddings()
    embedder._client = SimpleNamespace(embeddings=fake)
    return embedder, fake


def test_query_instruction_prefixes_queries_but_not_documents() -> None:
    embedder, fake = _embedder_with("Retrieve the governing clauses")
    embedder.embed_documents(["a clause"])
    embedder.embed_queries(["a question"])
    embedder.embed_query("another question")
    assert fake.inputs == [
        ["a clause"],
        ["Instruct: Retrieve the governing clauses\nQuery: a question"],
        ["Instruct: Retrieve the governing clauses\nQuery: another question"],
    ]


def test_no_instruction_embeds_queries_as_is() -> None:
    embedder, fake = _embedder_with("")
    embedder.embed_queries(["a question"])
    assert fake.inputs == [["a question"]]
