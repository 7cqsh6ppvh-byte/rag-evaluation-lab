"""Real vector retrieval over ``shared_core.vectorstore`` + ``shared_core.embeddings``.

The retrieval layer embeds the corpus with an offline-by-default embedding provider
(``HashFallbackProvider`` — deterministic, no heavy deps, no network) and stores the
vectors in a :class:`shared_core.vectorstore.VectorStore`. The in-memory store is the
offline/testing default; a pgvector-backed store is used transparently when a
``DatabaseManager`` is supplied. ``query`` embeds the question and returns the
top-k chunks by cosine similarity, so retrieval is genuinely semantic rather than a
character-overlap proxy.

``MockVectorSearchEngine`` is retained as a thin, backward-compatible alias built on
the same real engine so existing callers/tests keep working.
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional, Sequence

from shared_core.embeddings import EmbeddingProvider, get_embedding_provider
from shared_core.vectorstore import (
    VectorHit,
    VectorRecord,
    VectorStore,
    get_vector_store,
)

# Dimensionality of the offline HashFallbackProvider; matches its default.
DEFAULT_DIMENSIONS = 384


def _run(coro: Any) -> Any:
    """Run an async coroutine to completion from sync code."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    # Already inside a loop (rare in this codebase) — use a fresh loop.
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


class VectorSearchEngine:
    """Embedding-backed retrieval over a pluggable vector store.

    Args:
        corpus: optional initial corpus of ``{"id", "content", ...}`` dicts.
        provider: embedding provider (defaults to the offline hash fallback).
        store: vector store (defaults to an in-memory store, or pgvector when a
            ``db_manager`` is supplied).
        db_manager: when set (and ``offline=False``), retrieval persists vectors
            to pgvector instead of the in-memory store.
        offline: force the offline embedding/store path (the default).
        namespace: logical collection name for the (pgvector) store.
    """

    def __init__(
        self,
        corpus: Optional[List[Dict[str, Any]]] = None,
        *,
        provider: Optional[EmbeddingProvider] = None,
        store: Optional[VectorStore] = None,
        db_manager: Any = None,
        offline: bool = True,
        namespace: str = "rag_lab",
    ) -> None:
        self.provider = provider or get_embedding_provider(offline=offline)
        if store is not None:
            self.store = store
        else:
            self.store = get_vector_store(
                offline=offline,
                db_manager=db_manager,
                dimensions=DEFAULT_DIMENSIONS,
                namespace=namespace,
            )
            # pgvector stores need their table/extension created up front.
            setup = getattr(self.store, "setup", None)
            if callable(setup):
                setup()
        self._payloads: Dict[str, Dict[str, Any]] = {}
        if corpus:
            self.index(corpus)

    def _embed(self, text: str) -> List[float]:
        result = _run(self.provider.embed(text))
        return result.vector

    def index(self, documents: Sequence[Dict[str, Any]]) -> int:
        """Embed and store a batch of documents. Returns the number indexed."""
        records: List[VectorRecord] = []
        for i, doc in enumerate(documents):
            content = doc.get("content", "")
            doc_id = str(doc.get("id", i))
            payload = {**doc, "content": content, "id": doc_id}
            self._payloads[doc_id] = payload
            records.append(
                VectorRecord(
                    id=doc_id,
                    vector=self._embed(content),
                    payload=payload,
                )
            )
        self.store.add_many(records)
        return len(records)

    def query(self, text: str, k: int = 3) -> List[Dict[str, Any]]:
        """Return the top-``k`` chunks for ``text`` as ``{content, score, id}``."""
        if self.store.count() == 0:
            return []
        vector = self._embed(text)
        hits: List[VectorHit] = self.store.query(vector, top_k=k)
        results: List[Dict[str, Any]] = []
        for hit in hits:
            payload = hit.payload or self._payloads.get(hit.id, {})
            results.append(
                {
                    "id": hit.id,
                    "content": payload.get("content", ""),
                    "score": round(float(hit.score), 6),
                    "metadata": {
                        key: value
                        for key, value in payload.items()
                        if key not in ("content", "id")
                    },
                }
            )
        return results

    def count(self) -> int:
        """Number of indexed chunks."""
        return self.store.count()

    def clear(self) -> None:
        """Remove all indexed chunks."""
        self.store.clear()
        self._payloads.clear()


class MockVectorSearchEngine(VectorSearchEngine):
    """Backward-compatible alias — offline embedding retrieval over an in-memory store.

    Kept so existing imports/tests continue to work. New code should use
    :class:`VectorSearchEngine`.
    """

    def __init__(self, corpus: Optional[List[Dict[str, Any]]] = None) -> None:
        super().__init__(corpus or [], offline=True)
