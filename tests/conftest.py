import pytest
from shared_core.testing import MockDatabase, MockRedisClient

from rag_lab.runner import load_golden_questions, load_sample_corpus


@pytest.fixture
def mock_db():
    return MockDatabase()


@pytest.fixture
def mock_redis():
    return MockRedisClient()


@pytest.fixture
def goldens():
    return load_golden_questions()


@pytest.fixture
def corpus():
    return load_sample_corpus()


@pytest.fixture
def sample_corpus_docs():
    """Small deterministic corpus used across retrieval/ingestion tests."""
    return [
        {
            "id": "py",
            "source": "python.md",
            "content": (
                "Python is a programming language often used for data science. "
                "It has a large standard library."
            ),
        },
        {
            "id": "pg",
            "source": "postgres.md",
            "content": (
                "PostgreSQL is a relational database management system. "
                "pgvector adds vector similarity search to PostgreSQL."
            ),
        },
        {
            "id": "vs",
            "source": "vectors.md",
            "content": (
                "Vector search enables semantic similarity over embeddings. "
                "It finds nearest neighbors using cosine similarity."
            ),
        },
    ]
