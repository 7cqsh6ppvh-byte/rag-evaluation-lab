"""Retrieval tests: real embedding-backed vector search over the in-memory store."""

import pytest
from shared_core.vectorstore import InMemoryVectorStore

from rag_lab.retrieval import (
    DEFAULT_DIMENSIONS,
    MockVectorSearchEngine,
    VectorSearchEngine,
)


@pytest.fixture
def engine(sample_corpus_docs):
    return VectorSearchEngine(sample_corpus_docs, offline=True)


class TestVectorSearchEngine:
    def test_index_counts_documents(self, sample_corpus_docs):
        eng = VectorSearchEngine(offline=True)
        n = eng.index(sample_corpus_docs)
        assert n == 3
        assert eng.count() == 3

    def test_query_returns_results(self, engine):
        results = engine.query("Python data science", k=2)
        assert 0 < len(results) <= 2
        assert "content" in results[0]
        assert "score" in results[0]
        assert "id" in results[0]

    def test_query_respects_k(self, engine):
        assert len(engine.query("database vector search", k=1)) == 1

    def test_query_sorted_by_score(self, engine):
        results = engine.query("vector similarity embeddings", k=3)
        scores = [r["score"] for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_empty_corpus_returns_empty(self):
        assert VectorSearchEngine(offline=True).query("anything") == []

    def test_ids_unique_across_documents(self):
        # Two docs sharing a source must not collide in the store.
        docs = [
            {"id": "a", "source": "same", "content": "first document about cats"},
            {"id": "b", "source": "same", "content": "second document about dogs"},
        ]
        eng = VectorSearchEngine(docs, offline=True)
        assert eng.count() == 2

    def test_offline_embeddings_are_deterministic(self):
        e1 = VectorSearchEngine(offline=True)
        e2 = VectorSearchEngine(offline=True)
        v1 = e1._embed("deterministic text")
        v2 = e2._embed("deterministic text")
        assert v1 == v2
        assert len(v1) == DEFAULT_DIMENSIONS

    def test_clear(self, engine):
        engine.clear()
        assert engine.count() == 0
        assert engine.query("Python") == []

    def test_custom_store_injection(self, sample_corpus_docs):
        store = InMemoryVectorStore()
        eng = VectorSearchEngine(sample_corpus_docs, store=store, offline=True)
        assert store.count() == 3
        assert eng.store is store


class TestMockVectorSearchEngineCompat:
    def test_backward_compatible_alias(self, sample_corpus_docs):
        eng = MockVectorSearchEngine(sample_corpus_docs)
        results = eng.query("Python", k=2)
        assert len(results) > 0
        assert "content" in results[0]

    def test_empty_corpus(self):
        assert MockVectorSearchEngine([]).query("anything") == []
