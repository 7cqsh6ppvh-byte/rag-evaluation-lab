"""Ingestion pipeline tests: chunking, dedup, embedding, and indexing."""

from shared_core.docparse import ChunkStrategy

from rag_lab.ingestion import IngestionPipeline, chunk_documents
from rag_lab.retrieval import VectorSearchEngine


class TestChunkDocuments:
    def test_basic_chunking(self, sample_corpus_docs):
        chunks = chunk_documents(sample_corpus_docs, chunk_size=40)
        assert len(chunks) > len(sample_corpus_docs)
        assert all(c.content for c in chunks)
        assert all(c.content_hash for c in chunks)

    def test_chunk_ids_are_unique(self):
        docs = [
            {"id": "a", "source": "shared", "content": "one. two. three."},
            {"id": "b", "source": "shared", "content": "four. five. six."},
        ]
        chunks = chunk_documents(docs, strategy=ChunkStrategy.SEMANTIC, chunk_size=10)
        ids = [c.id for c in chunks]
        assert len(ids) == len(set(ids))

    def test_deduplicates_identical_chunks(self):
        docs = [
            {"id": "a", "content": "duplicate content here"},
            {"id": "b", "content": "duplicate content here"},
        ]
        chunks = chunk_documents(docs)
        assert len(chunks) == 1

    def test_empty_content(self):
        assert chunk_documents([{"id": "x", "content": ""}]) == []

    def test_preserves_metadata(self):
        docs = [{"id": "a", "content": "hello world", "title": "Greeting"}]
        chunks = chunk_documents(docs)
        assert chunks[0].metadata.get("title") == "Greeting"


class TestIngestionPipeline:
    def test_ingest_indexes_chunks(self, sample_corpus_docs):
        engine = VectorSearchEngine(offline=True)
        result = IngestionPipeline(engine).ingest(sample_corpus_docs)
        assert result.documents == 3
        assert result.indexed == engine.count()
        assert result.chunks == result.indexed
        assert set(result.sources)

    def test_ingest_then_query(self, sample_corpus_docs):
        engine = VectorSearchEngine(offline=True)
        IngestionPipeline(engine, strategy=ChunkStrategy.SEMANTIC).ingest(
            sample_corpus_docs
        )
        results = engine.query("vector similarity embeddings", k=2)
        assert len(results) > 0

    def test_duplicate_documents_collapse(self):
        engine = VectorSearchEngine(offline=True)
        docs = [
            {"id": "a", "content": "same sentence here."},
            {"id": "b", "content": "same sentence here."},
        ]
        result = IngestionPipeline(engine).ingest(docs)
        assert result.duplicates_removed >= 1
        assert engine.count() == 1

    def test_default_engine_created(self):
        pipeline = IngestionPipeline()
        result = pipeline.ingest([{"id": "x", "content": "hello world content"}])
        assert result.indexed >= 1
