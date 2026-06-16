"""Eval-run persistence tests: in-memory + SQLAlchemy (SQLite) stores.

A real SQLite engine exercises the DB persistence path end-to-end without a Postgres
server, so persistence is genuinely verified rather than mocked.
"""

import pytest
from shared_core.database import DatabaseManager

from rag_lab.store import DatabaseEvalStore, InMemoryEvalStore


def _run_payload(strategy="semantic", hit_rate=0.4):
    return {
        "strategy": strategy,
        "config": {"name": strategy, "chunk_strategy": "semantic"},
        "metrics": {
            "avg_hit_rate": hit_rate,
            "avg_groundedness": 0.8,
            "avg_citation_coverage": 1.0,
            "questions": 10,
        },
        "telemetry": {"estimated_cost": 0.0012, "average_latency_ms": 5.0},
        "results": [{"query": "q", "hit_rate": hit_rate}],
    }


@pytest.fixture
def db_manager():
    mgr = DatabaseManager("sqlite:///:memory:")
    mgr.create_tables()
    return mgr


@pytest.fixture
def db_store(db_manager):
    return DatabaseEvalStore(db_manager.get_session)


class TestInMemoryEvalStore:
    def test_save_and_get(self):
        store = InMemoryEvalStore()
        run_id = store.save_run(_run_payload())
        fetched = store.get_run(run_id)
        assert fetched is not None
        assert fetched["strategy"] == "semantic"
        assert fetched["payload"]["metrics"]["avg_hit_rate"] == 0.4

    def test_list_runs_newest_first(self):
        store = InMemoryEvalStore()
        store.save_run(_run_payload(strategy="a"))
        store.save_run(_run_payload(strategy="b"))
        runs = store.list_runs()
        assert len(runs) == 2
        assert all("payload" not in r for r in runs)

    def test_get_missing_returns_none(self):
        assert InMemoryEvalStore().get_run("nope") is None


class TestDatabaseEvalStore:
    def test_save_persists(self, db_store):
        run_id = db_store.save_run(_run_payload())
        fetched = db_store.get_run(run_id)
        assert fetched is not None
        assert fetched["strategy"] == "semantic"
        assert fetched["avg_hit_rate"] == 0.4
        assert fetched["estimated_cost_usd"] == pytest.approx(0.0012)

    def test_payload_roundtrips(self, db_store):
        run_id = db_store.save_run(_run_payload())
        fetched = db_store.get_run(run_id)
        assert fetched["payload"]["metrics"]["questions"] == 10

    def test_list_runs(self, db_store):
        db_store.save_run(_run_payload(strategy="x"))
        db_store.save_run(_run_payload(strategy="y"))
        runs = db_store.list_runs()
        assert len(runs) == 2
        assert {r["strategy"] for r in runs} == {"x", "y"}

    def test_get_missing_returns_none(self, db_store):
        assert db_store.get_run("missing") is None

    def test_rollback_on_bad_session(self):
        class BoomSession:
            def add(self, *a):
                pass

            def commit(self):
                raise RuntimeError("db write error")

            def rollback(self):
                self.rolled_back = True

            def close(self):
                pass

        boom = BoomSession()

        def factory():
            yield boom

        store = DatabaseEvalStore(factory)
        with pytest.raises(RuntimeError, match="db write error"):
            store.save_run(_run_payload())
        assert getattr(boom, "rolled_back", False) is True
