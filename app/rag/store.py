"""Vector store abstraction with Qdrant and in-memory implementations.

The protocol exists for two reasons. It keeps the default test suite
credential-free and fast — ``InMemoryStore`` runs the same contract as Qdrant —
and it means swapping the backing store later touches one file rather than the
agent.

Both AAOIFI editions live in one collection. Every point carries ``lang``, which
has a payload index, and a search can be restricted to one language. A second
collection per language would double the configuration for no gain: filtered
search on an indexed keyword field is what Qdrant is built for.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from qdrant_client.http.exceptions import ResponseHandlingException

from app.rag.chunking import Chunk

# A 3072-dim vector is ~65 KB as JSON, so this is ~2 MB a request: small enough
# not to stall a slow uplink against the free cluster.
UPSERT_BATCH = 32
UPSERT_ATTEMPTS = 5
UPSERT_BACKOFF_SECONDS = 2.0


@dataclass(frozen=True)
class SearchHit:
    """One retrieved chunk, carrying everything needed to cite it.

    The payload is denormalised deliberately: a retrieval result must be
    directly citable without a second lookup against the corpus files, which the
    deployed container does not ship.
    """

    chunk_id: str
    score: float
    doc_id: str
    title: str
    heading: str
    section_label: str
    citation: str
    text: str
    breadcrumb: str = ""
    lang: str = "en"

    def embedding_context(self) -> str:
        """Text handed to the reranker.

        Includes the breadcrumb, so the cross-encoder sees which standard and
        section a clause belongs to. AAOIFI clauses are elliptical, and the
        lineage is often what makes relevance judgeable at all.
        """
        if not self.breadcrumb:
            return self.text
        return f"{self.breadcrumb}\n\n{self.text}"

    def to_log(self) -> dict[str, Any]:
        """Compact form for structured logs."""
        return {
            "chunk_id": self.chunk_id,
            "score": round(self.score, 4),
            "doc_id": self.doc_id,
            "citation": self.citation,
        }


def _payload(chunk: Chunk) -> dict[str, Any]:
    return {
        "chunk_id": chunk.chunk_id,
        "doc_id": chunk.doc_id,
        "title": chunk.title,
        "topic": chunk.topic,
        "heading": chunk.heading,
        "section_label": chunk.section_label,
        "citation": chunk.citation,
        "text": chunk.text,
        "breadcrumb": chunk.breadcrumb,
        "lang": chunk.lang,
        "standard_no": chunk.standard_no,
        "page": chunk.page,
    }


# Fields searches filter on. Qdrant filters unindexed fields too, but slowly,
# and its docs ask for an index on any field used in a filter.
PAYLOAD_INDEXES = {
    "lang": qmodels.PayloadSchemaType.KEYWORD,
    "standard_no": qmodels.PayloadSchemaType.INTEGER,
}


def _hit(payload: dict[str, Any], score: float) -> SearchHit:
    return SearchHit(
        chunk_id=payload.get("chunk_id", ""),
        score=score,
        doc_id=payload.get("doc_id", ""),
        title=payload.get("title", ""),
        heading=payload.get("heading", ""),
        section_label=payload.get("section_label", ""),
        citation=payload.get("citation", ""),
        text=payload.get("text", ""),
        breadcrumb=payload.get("breadcrumb", ""),
        # Points ingested before the Arabic edition existed are all English.
        lang=payload.get("lang") or "en",
    )


def _lang_filter(lang: str | None) -> qmodels.Filter | None:
    """A filter keeping one language's points, or None for all of them."""
    if not lang:
        return None
    return qmodels.Filter(
        must=[qmodels.FieldCondition(key="lang", match=qmodels.MatchValue(value=lang))]
    )


@runtime_checkable
class VectorStore(Protocol):
    """Storage and similarity search over corpus chunks."""

    def ensure_collection(self, dim: int, recreate: bool = False) -> None:
        """Create the collection if absent, validating its dimension."""
        ...

    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]) -> int:
        """Insert or replace chunks. Returns the number written."""
        ...

    def search(
        self,
        vector: list[float],
        top_k: int,
        score_threshold: float | None = None,
        lang: str | None = None,
    ) -> list[SearchHit]:
        """Return the nearest chunks by cosine similarity, optionally in one language."""
        ...

    def count(self, lang: str | None = None) -> int:
        """Number of stored vectors, optionally in one language."""
        ...

    def ping(self) -> bool:
        """True if the store is reachable."""
        ...


class QdrantStore:
    """Vector store backed by a Qdrant Cloud collection."""

    def __init__(
        self,
        url: str,
        api_key: str,
        collection: str,
        timeout: float = 20.0,
        client: QdrantClient | None = None,
    ) -> None:
        self._collection = collection
        self._client = client or QdrantClient(
            url=url, api_key=api_key, timeout=int(timeout)
        )

    @property
    def collection(self) -> str:
        return self._collection

    def _exists(self) -> bool:
        return self._client.collection_exists(self._collection)

    def ensure_collection(self, dim: int, recreate: bool = False) -> None:
        if recreate and self._exists():
            self._client.delete_collection(self._collection)

        if not self._exists():
            self._client.create_collection(
                collection_name=self._collection,
                vectors_config=qmodels.VectorParams(
                    size=dim, distance=qmodels.Distance.COSINE
                ),
            )
            self._ensure_indexes()
            return

        info = self._client.get_collection(self._collection)
        params = info.config.params.vectors
        existing = params.size if hasattr(params, "size") else None
        if existing is not None and existing != dim:
            raise RuntimeError(
                f"collection {self._collection!r} has {existing}-dim vectors but the "
                f"configured embedding model produces {dim}. Re-run with --recreate "
                f"to rebuild it."
            )
        self._ensure_indexes(info.payload_schema or {})

    def _ensure_indexes(self, existing: dict[str, Any] | None = None) -> None:
        """Create any missing payload index. Indexing an existing collection is
        allowed, so an English-only collection gains them on its next ingest."""
        existing = existing or {}
        for field, schema in PAYLOAD_INDEXES.items():
            if field not in existing:
                self._client.create_payload_index(
                    collection_name=self._collection,
                    field_name=field,
                    field_schema=schema,
                    wait=True,
                )

    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]) -> int:
        if len(chunks) != len(vectors):
            raise ValueError(
                f"chunk/vector count mismatch: {len(chunks)} vs {len(vectors)}"
            )
        if not chunks:
            return 0

        points = [
            qmodels.PointStruct(
                id=chunk.point_id(), vector=vector, payload=_payload(chunk)
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]

        for start in range(0, len(points), UPSERT_BATCH):
            self._upsert_batch(points[start : start + UPSERT_BATCH])
        return len(points)

    def _upsert_batch(self, batch: list[qmodels.PointStruct]) -> None:
        """Write one batch, retrying transport failures.

        Retrying is safe because point IDs are deterministic, and it matters
        because the vectors in hand were paid for: one stalled request must not
        discard a whole ingest's embeddings.
        """
        for attempt in range(1, UPSERT_ATTEMPTS + 1):
            try:
                self._client.upsert(
                    collection_name=self._collection, points=batch, wait=True
                )
                return
            except ResponseHandlingException:
                if attempt == UPSERT_ATTEMPTS:
                    raise
                time.sleep(UPSERT_BACKOFF_SECONDS * 2 ** (attempt - 1))

    def search(
        self,
        vector: list[float],
        top_k: int,
        score_threshold: float | None = None,
        lang: str | None = None,
    ) -> list[SearchHit]:
        response = self._client.query_points(
            collection_name=self._collection,
            query=vector,
            query_filter=_lang_filter(lang),
            limit=top_k,
            score_threshold=score_threshold,
            with_payload=True,
        )
        return [_hit(p.payload or {}, p.score) for p in response.points]

    def count(self, lang: str | None = None) -> int:
        if not self._exists():
            return 0
        return self._client.count(
            self._collection, count_filter=_lang_filter(lang), exact=True
        ).count

    def ping(self) -> bool:
        try:
            self._client.get_collections()
            return True
        except Exception:
            return False


class InMemoryStore:
    """In-process vector store used by tests and offline development.

    Exact cosine search over a Python list. At corpus scale (~30 chunks) this is
    not merely adequate but faster than a network call.
    """

    def __init__(self) -> None:
        self._dim: int | None = None
        self._points: dict[str, tuple[list[float], dict[str, Any]]] = {}

    def ensure_collection(self, dim: int, recreate: bool = False) -> None:
        if recreate:
            self._points.clear()
            self._dim = None
        if self._dim is not None and self._dim != dim:
            raise RuntimeError(
                f"store holds {self._dim}-dim vectors but {dim} was requested"
            )
        self._dim = dim

    def upsert(self, chunks: list[Chunk], vectors: list[list[float]]) -> int:
        if len(chunks) != len(vectors):
            raise ValueError(
                f"chunk/vector count mismatch: {len(chunks)} vs {len(vectors)}"
            )
        for chunk, vector in zip(chunks, vectors, strict=True):
            if self._dim is not None and len(vector) != self._dim:
                raise RuntimeError(
                    f"vector for {chunk.chunk_id} has {len(vector)} dims, expected {self._dim}"
                )
            self._points[chunk.point_id()] = (list(vector), _payload(chunk))
        return len(chunks)

    def search(
        self,
        vector: list[float],
        top_k: int,
        score_threshold: float | None = None,
        lang: str | None = None,
    ) -> list[SearchHit]:
        scored: list[tuple[float, dict[str, Any]]] = []
        for stored, payload in self._points.values():
            if lang and (payload.get("lang") or "en") != lang:
                continue
            score = sum(a * b for a, b in zip(vector, stored, strict=True))
            if score_threshold is None or score >= score_threshold:
                scored.append((score, payload))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [_hit(payload, score) for score, payload in scored[:top_k]]

    def count(self, lang: str | None = None) -> int:
        if not lang:
            return len(self._points)
        return sum((p.get("lang") or "en") == lang for _, p in self._points.values())

    def ping(self) -> bool:
        return True
