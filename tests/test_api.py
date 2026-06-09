from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient


def _make_client():
    mock_db = MagicMock()
    mock_redis = MagicMock()
    mock_redis.ping.return_value = True
    with (
        patch("rag_lab.main.db_manager", mock_db),
        patch("rag_lab.main.redis_manager", mock_redis),
    ):
        from rag_lab.main import app

        return TestClient(app)


def test_query_endpoint():
    client = _make_client()
    response = client.post("/query", json={"query": "What is Python?", "k": 2})
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "citations" in data


def test_query_empty_returns_no_info():
    client = _make_client()
    response = client.post("/query", json={"query": "xxxxxxxxx", "k": 2})
    assert response.status_code == 200
    data = response.json()
    assert "sufficient information" in data["answer"]


def test_eval_run_with_corpus():
    client = _make_client()
    response = client.post(
        "/eval/run",
        json={
            "queries": [
                {"query": "What is Python?", "gold_contexts": ["Python is a language"]}
            ],
            "strategy_name": "test",
            "corpus": [{"id": 0, "content": "Python is a language."}],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["strategy"] == "test"
    assert len(data["results"]) == 1
    assert "report" in data


def test_eval_run_no_corpus():
    client = _make_client()
    response = client.post(
        "/eval/run",
        json={
            "queries": [
                {
                    "query": "Test query",
                    "gold_contexts": ["Test context"],
                }
            ],
            "strategy_name": "default",
        },
    )
    assert response.status_code == 200
    assert len(response.json()["results"]) == 1
