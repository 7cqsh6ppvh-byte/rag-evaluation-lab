import pytest
from rag_lab.retrieval import MockVectorSearchEngine


@pytest.fixture
def sample_corpus():
    return [
        {"id": 0, "content": "Python is a programming language often used for data science."},
        {"id": 1, "content": "PostgreSQL is a relational database management system."},
        {"id": 2, "content": "Vector search enables semantic similarity over embeddings."},
    ]


@pytest.fixture
def engine(sample_corpus):
    return MockVectorSearchEngine(sample_corpus)


class TestMockVectorSearchEngine:
    def test_query_returns_results(self, engine):
        results = engine.query("Python data science")
        assert len(results) > 0

    def test_query_no_match(self, engine):
        results = engine.query("xxxxxxxx")
        assert results == []

    def test_query_respects_k(self, engine):
        results = engine.query("database vector search", k=1)
        assert len(results) <= 1

    def test_query_sorted_by_score(self, engine):
        results = engine.query("database Python")
        assert len(results) >= 2
        assert results[0]["score"] >= results[-1]["score"]

    def test_empty_corpus(self):
        engine = MockVectorSearchEngine([])
        results = engine.query("anything")
        assert results == []

    def test_result_has_content_and_score(self, engine):
        results = engine.query("Python")
        assert len(results) > 0
        assert "content" in results[0]
        assert "score" in results[0]
        assert results[0]["score"] > 0
