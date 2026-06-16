"""Corpus ingestion pipeline: documents -> chunk -> embed -> store.

Takes raw documents (text + metadata), splits them with
``shared_core.docparse.chunk_text`` under a configurable strategy/chunk size,
deduplicates chunks by SHA-256 content hash (``compute_hash`` / ``filter_duplicates``),
and indexes the resulting chunks into a :class:`rag_lab.retrieval.VectorSearchEngine`.

The pipeline is offline-first: chunking and the default embedding provider need no
network, no API keys, and no heavy ML dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from shared_core.docparse import ChunkStrategy, chunk_text, compute_hash, get_parser

from .retrieval import VectorSearchEngine


@dataclass
class Chunk:
    """A single ingestible chunk with provenance back to its source document."""

    id: str
    content: str
    source: str
    chunk_index: int
    content_hash: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_doc(self) -> Dict[str, Any]:
        """Render as a retrieval document dict."""
        return {
            "id": self.id,
            "content": self.content,
            "source": self.source,
            "chunk_index": self.chunk_index,
            "content_hash": self.content_hash,
            **self.metadata,
        }


@dataclass
class IngestionResult:
    """Outcome of an ingestion run."""

    documents: int
    chunks: int
    duplicates_removed: int
    indexed: int
    sources: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "documents": self.documents,
            "chunks": self.chunks,
            "duplicates_removed": self.duplicates_removed,
            "indexed": self.indexed,
            "sources": self.sources,
        }


def chunk_documents(
    documents: Sequence[Dict[str, Any]],
    *,
    strategy: ChunkStrategy = ChunkStrategy.SEMANTIC,
    chunk_size: int = 512,
    overlap: int = 64,
) -> List[Chunk]:
    """Split ``documents`` into deduplicated :class:`Chunk` objects.

    Each document is a dict with at least ``content`` and an optional ``source``
    / ``id``. Chunks are deduplicated globally by content hash, preserving order.
    """
    chunks: List[Chunk] = []
    seen: set[str] = set()
    for doc_idx, doc in enumerate(documents):
        content = doc.get("content", "")
        source = str(doc.get("source") or doc.get("id") or f"doc-{doc_idx}")
        # A per-document unique key so chunk ids never collide across documents
        # that happen to share a ``source`` (e.g. many golds under one corpus).
        doc_key = str(doc.get("id") or doc.get("source") or f"doc-{doc_idx}")
        metadata = {
            key: value
            for key, value in doc.items()
            if key not in ("content", "source", "id")
        }
        pieces = chunk_text(
            content, strategy=strategy, chunk_size=chunk_size, overlap=overlap
        )
        for piece_idx, piece in enumerate(pieces):
            piece = piece.strip()
            if not piece:
                continue
            content_hash = compute_hash(piece)
            if content_hash in seen:
                continue
            seen.add(content_hash)
            chunks.append(
                Chunk(
                    id=f"{doc_key}::chunk-{piece_idx}",
                    content=piece,
                    source=source,
                    chunk_index=piece_idx,
                    content_hash=content_hash,
                    metadata=metadata,
                )
            )
    return chunks


class IngestionPipeline:
    """Drives corpus -> chunk -> embed -> store against a vector search engine."""

    def __init__(
        self,
        engine: Optional[VectorSearchEngine] = None,
        *,
        strategy: ChunkStrategy = ChunkStrategy.SEMANTIC,
        chunk_size: int = 512,
        overlap: int = 64,
    ) -> None:
        self.engine = engine or VectorSearchEngine(offline=True)
        self.strategy = strategy
        self.chunk_size = chunk_size
        self.overlap = overlap

    def ingest(self, documents: Sequence[Dict[str, Any]]) -> IngestionResult:
        """Chunk, dedup, embed, and index a batch of documents."""
        raw_chunk_count = 0
        for doc in documents:
            raw_chunk_count += len(
                chunk_text(
                    doc.get("content", ""),
                    strategy=self.strategy,
                    chunk_size=self.chunk_size,
                    overlap=self.overlap,
                )
            )
        chunks = chunk_documents(
            documents,
            strategy=self.strategy,
            chunk_size=self.chunk_size,
            overlap=self.overlap,
        )
        indexed = self.engine.index([c.to_doc() for c in chunks])
        sources = sorted({c.source for c in chunks})
        return IngestionResult(
            documents=len(documents),
            chunks=len(chunks),
            duplicates_removed=max(raw_chunk_count - len(chunks), 0),
            indexed=indexed,
            sources=sources,
        )

    def ingest_directory(self, directory: str) -> IngestionResult:
        """Parse and ingest every supported file in a directory (offline parsers)."""
        docs: List[Dict[str, Any]] = []
        base = Path(directory)
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            try:
                parser = get_parser(path.name)
            except Exception:
                continue
            parsed = parser.parse(path.read_bytes(), filename=path.name)
            docs.append(
                {
                    "id": path.stem,
                    "source": path.name,
                    "content": parsed.text,
                    "title": parsed.title or path.stem,
                }
            )
        return self.ingest(docs)
