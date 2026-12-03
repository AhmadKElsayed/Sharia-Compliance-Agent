"""Corpus ingestion: load, chunk, embed, and upsert into the vector store.

Also holds the factories that assemble an embedder and store from settings, so
the API and the ingest CLI construct them the same way.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.config import Settings, get_settings
from app.rag.chunking import Chunk, chunk_documents
from app.rag.embedder import Embedder, OpenRouterEmbedder
from app.rag.pdf_loader import load_pdf_corpus
from app.rag.store import QdrantStore, VectorStore

CORPUS_DIR = Path(__file__).resolve().parents[2] / "corpus" / "pdf"

AAOIFI_PDF = CORPUS_DIR / "Shariaa-Standards-ENG.pdf"
AAOIFI_PDF_AR = CORPUS_DIR / "Shariaah-Standards-ARB.pdf"
DEMO_DIR = Path(__file__).resolve().parents[2] / "corpus" / "demo"

LANGS = ("en", "ar", "all")


def _load_english(corpus_dir: Path) -> tuple[list[Chunk], str, int]:
    aaoifi = corpus_dir / AAOIFI_PDF.name
    if aaoifi.exists():
        from app.rag.aaoifi import extract_chunks

        chunks = extract_chunks(aaoifi)
        return chunks, "AAOIFI Shari'ah Standards (EN)", len({c.doc_id for c in chunks})

    # No AAOIFI volume: fall back to the synthetic demo manuals, read from the
    # given directory when it holds PDFs, otherwise from corpus/demo.
    demo_dir = corpus_dir if any(corpus_dir.glob("*.pdf")) else DEMO_DIR
    documents = load_pdf_corpus(demo_dir)
    return chunk_documents(documents), "demo corpus", len(documents)


def _load_arabic(corpus_dir: Path) -> tuple[list[Chunk], str, int]:
    aaoifi = corpus_dir / AAOIFI_PDF_AR.name
    if not aaoifi.exists():
        raise FileNotFoundError(
            f"Arabic edition not found at {aaoifi}; there is no Arabic demo corpus"
        )
    from app.rag.aaoifi_ar import extract_chunks_ar

    chunks = extract_chunks_ar(aaoifi)
    return chunks, "AAOIFI Shari'ah Standards (AR)", len({c.doc_id for c in chunks})


def load_chunks(
    corpus_dir: Path = CORPUS_DIR, lang: str = "en"
) -> tuple[list[Chunk], str, int]:
    """Load corpus chunks, returning them with the source name and doc count.

    ``lang`` selects the edition: ``en``, ``ar``, or ``all`` for both. Both
    editions go into one collection, told apart by each point's ``lang``.
    """
    if lang not in LANGS:
        raise ValueError(f"lang must be one of {LANGS}, not {lang!r}")
    if lang == "en":
        return _load_english(corpus_dir)
    if lang == "ar":
        return _load_arabic(corpus_dir)
    en, en_source, en_docs = _load_english(corpus_dir)
    ar, ar_source, ar_docs = _load_arabic(corpus_dir)
    return en + ar, f"{en_source} + {ar_source}", en_docs + ar_docs


def build_embedder(settings: Settings | None = None) -> Embedder:
    """Construct the configured embedder."""
    s = settings or get_settings()
    return OpenRouterEmbedder(
        api_key=s.openrouter_api_key,
        model=s.openrouter_embedding_model,
        dim=s.embedding_dim,
        base_url=s.openrouter_base_url,
        timeout=s.llm_timeout_seconds,
        max_retries=s.llm_max_retries,
        query_instruction=s.embedding_query_instruction,
    )


def build_store(settings: Settings | None = None) -> VectorStore:
    """Construct the configured vector store."""
    s = settings or get_settings()
    return QdrantStore(
        url=s.qdrant_url,
        api_key=s.qdrant_api_key,
        collection=s.qdrant_collection,
        timeout=s.qdrant_timeout_seconds,
    )


@dataclass
class IngestReport:
    """Outcome of an ingest run."""

    documents: int
    chunks: int
    upserted: int
    total_in_store: int
    embedding_model: str
    collection: str
    recreated: bool
    source: str = ""

    def summary(self) -> str:
        action = "recreated" if self.recreated else "updated"
        return (
            f"{action} collection {self.collection!r}: "
            f"{self.source}: {self.documents} documents -> {self.chunks} chunks -> "
            f"{self.upserted} upserted ({self.total_in_store} total in store) "
            f"using {self.embedding_model}"
        )


def ingest(
    store: VectorStore,
    embedder: Embedder,
    corpus_dir: Path = CORPUS_DIR,
    recreate: bool = False,
    lang: str = "en",
) -> IngestReport:
    """Chunk the corpus, embed it, and write it to the store.

    Idempotent: point IDs derive from chunk IDs, so re-running replaces in place
    rather than duplicating.
    """
    chunks, source, doc_count = load_chunks(corpus_dir, lang)
    if not chunks:
        raise RuntimeError(f"no chunks produced from {corpus_dir}")

    store.ensure_collection(embedder.dim, recreate=recreate)
    vectors = embedder.embed_documents([c.embedding_text() for c in chunks])
    upserted = store.upsert(chunks, vectors)

    return IngestReport(
        documents=doc_count,
        chunks=len(chunks),
        upserted=upserted,
        total_in_store=store.count(),
        embedding_model=getattr(embedder, "model", type(embedder).__name__),
        collection=getattr(store, "collection", "in-memory"),
        recreated=recreate,
        source=source,
    )
