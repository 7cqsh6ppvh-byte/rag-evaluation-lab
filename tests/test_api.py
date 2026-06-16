"""API tests: every endpoint, success + error paths, fully offline.

The lifespan DB probe is neutralized so tests never touch a real database — the
in-memory eval store is used, exactly as in offline production.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(monkeypatch):
    import rag_lab.db as db_module
    import rag_lab.main as main_module

    # Force the offline path: probe returns False, no DB manager.
    monkeypatch.setattr(db_module, "check_db", lambda: False)
    monkeypatch.setattr(db_module, "db_available", False)
    # Fresh in-memory store + retrieval engine per test.
    main_module.store = db_module.InMemoryEvalStore()
    main_module.db_manager = None
    main_module.retrieval_engine.clear()
    with TestClient(main_module.app) as c:
        yield c


def _ingest(client):
    return client.post(
        "/ingest",
        json={
            "documents": [
                {
                    "id": "d1",
                    "content": (
                        "Vector search enables semantic similarity over embeddings. "
                        "It uses cosine similarity to rank results."
                    ),
                },
                {
                    "id": "d2",
                    "content": "Python is a programming language for data science.",
                },
            ]
        },
    )


class TestIngest:
    def test_ingest_success(self, client):
        resp = _ingest(client)
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ingested"
        assert data["documents"] == 2
        assert data["indexed"] >= 2
        assert data["total_chunks"] >= 2

    def test_ingest_custom_strategy(self, client):
        resp = client.post(
            "/ingest",
            json={
                "documents": [{"id": "x", "content": "alpha beta gamma delta epsilon"}],
                "strategy": "fixed",
                "chunk_size": 10,
            },
        )
        assert resp.status_code == 200
        assert resp.json()["chunks"] >= 1

    def test_ingest_invalid_strategy(self, client):
        resp = client.post(
            "/ingest",
            json={"documents": [{"id": "x", "content": "hi"}], "strategy": "nope"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"] == "VALIDATION_ERROR"


class TestQuery:
    def test_query_after_ingest(self, client):
        _ingest(client)
        resp = client.post("/query", json={"query": "vector similarity", "k": 2})
        assert resp.status_code == 200
        data = resp.json()
        assert "answer" in data
        assert "citations" in data
        assert len(data["retrieved_chunks"]) <= 2

    def test_query_empty_index_returns_no_info(self, client):
        resp = client.post("/query", json={"query": "anything", "k": 2})
        assert resp.status_code == 200
        assert "sufficient information" in resp.json()["answer"]

    def test_query_with_mocked_llm(self, client):
        _ingest(client)
        resp = client.post(
            "/query",
            json={
                "query": "vector search",
                "k": 2,
                "mocked_response": "A mocked grounded answer.",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["answer"] == "A mocked grounded answer."
        assert data["telemetry"]["model"]


class TestEvalRun:
    def test_eval_run_with_corpus(self, client):
        resp = client.post(
            "/eval/run",
            json={
                "queries": [
                    {
                        "query": "What is Python?",
                        "gold_contexts": ["Python is a language"],
                    }
                ],
                "strategy_name": "test",
                "corpus": [{"id": "0", "content": "Python is a language."}],
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["strategy"] == "test"
        assert len(data["results"]) == 1
        assert "report" in data
        assert "id" in data  # persisted

    def test_eval_run_self_contained(self, client):
        resp = client.post(
            "/eval/run",
            json={
                "queries": [
                    {"query": "Test query", "gold_contexts": ["Test context here"]}
                ],
                "strategy_name": "default",
            },
        )
        assert resp.status_code == 200
        assert resp.json()["metrics"]["questions"] == 1

    def test_eval_run_no_persist(self, client):
        resp = client.post(
            "/eval/run",
            json={
                "queries": [{"query": "q", "gold_contexts": ["c"]}],
                "persist": False,
            },
        )
        assert resp.status_code == 200
        assert "id" not in resp.json()

    def test_eval_run_empty_queries_uses_bundled_goldens(self, client):
        # Regression: the dashboard "Run eval" button posts queries:[]. The endpoint
        # must load the bundled golden dataset + sample corpus instead of persisting
        # an empty, all-zero, 0-question run.
        resp = client.post(
            "/eval/run",
            json={"queries": [], "strategy_name": "bundled"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["metrics"]["questions"] > 0
        assert len(data["results"]) > 0
        assert "id" in data  # still persisted

    def test_eval_run_custom_config(self, client):
        resp = client.post(
            "/eval/run",
            json={
                "queries": [{"query": "q", "gold_contexts": ["context"]}],
                "config": {
                    "name": "fixed-small",
                    "chunk_strategy": "fixed",
                    "chunk_size": 64,
                    "top_k": 2,
                },
            },
        )
        assert resp.status_code == 200
        assert resp.json()["config"]["chunk_strategy"] == "fixed"


class TestEvalResults:
    def test_list_empty(self, client):
        resp = client.get("/eval/results")
        assert resp.status_code == 200
        assert resp.json()["runs"] == []

    def test_list_after_run(self, client):
        client.post(
            "/eval/run",
            json={"queries": [{"query": "q", "gold_contexts": ["c"]}]},
        )
        runs = client.get("/eval/results").json()["runs"]
        assert len(runs) == 1
        assert "avg_hit_rate" in runs[0]

    def test_get_by_id(self, client):
        run = client.post(
            "/eval/run",
            json={"queries": [{"query": "q", "gold_contexts": ["c"]}]},
        ).json()
        resp = client.get(f"/eval/results/{run['id']}")
        assert resp.status_code == 200
        assert resp.json()["strategy"] == "default"

    def test_get_missing_404(self, client):
        resp = client.get("/eval/results/does-not-exist")
        assert resp.status_code == 404


class TestCompare:
    def test_compare_get_bundled(self, client):
        resp = client.get("/eval/compare?strategy_a=semantic&strategy_b=fixed")
        assert resp.status_code == 200
        data = resp.json()
        assert "deltas" in data
        assert data["winner"] in {"semantic", "fixed", "tie"}

    def test_compare_post(self, client):
        resp = client.post(
            "/eval/compare",
            json={
                "queries": [
                    {"query": "What is RAG?", "gold_contexts": ["RAG retrieves docs"]}
                ],
                "corpus": [
                    {"id": "0", "content": "RAG retrieves docs before answering."}
                ],
                "config_a": {"name": "semantic", "chunk_strategy": "semantic"},
                "config_b": {"name": "fixed", "chunk_strategy": "fixed"},
            },
        )
        assert resp.status_code == 200
        assert set(resp.json()["deltas"]) == {
            "avg_hit_rate",
            "avg_groundedness",
            "avg_citation_coverage",
        }


class TestHealth:
    def test_health_offline_degraded(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["service"] == "rag-evaluation-lab"
        assert data["dependencies"]["database"] == "offline"

    def test_health_with_db(self, monkeypatch):
        import rag_lab.db as db_module
        import rag_lab.main as main_module

        monkeypatch.setattr(db_module, "check_db", lambda: False)
        main_module.store = db_module.InMemoryEvalStore()

        class FakeMgr:
            class _S:
                def __enter__(self):
                    return self

                def __exit__(self, *a):
                    return False

                def execute(self, *a):
                    return None

            def SessionLocal(self):
                return self._S()

        main_module.db_manager = FakeMgr()

        class FakeRedis:
            def ping(self):
                return True

        monkeypatch.setattr(main_module, "redis_manager", FakeRedis())
        with TestClient(main_module.app) as c:
            resp = c.get("/health")
        main_module.db_manager = None
        assert resp.status_code == 200
        assert resp.json()["dependencies"]["database"] == "online"
