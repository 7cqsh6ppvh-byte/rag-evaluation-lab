"""Worker tests: the Celery app imports with no broker and the pure task helper runs."""

from rag_lab import worker
from rag_lab.store import InMemoryEvalStore


def test_celery_app_importable_without_broker():
    assert worker.celery_app is not None
    assert "rag_lab.run_evaluation_task" in worker.celery_app.tasks


def test_run_evaluation_pipeline_offline(goldens):
    result = worker.run_evaluation_pipeline(
        goldens[:3], strategy_name="worker-test", persist=False
    )
    assert result["strategy"] == "worker-test"
    assert result["metrics"]["questions"] == 3
    assert "report" in result


def test_run_evaluation_pipeline_persists(monkeypatch, goldens):
    store = InMemoryEvalStore()
    monkeypatch.setattr(worker, "_resolve_store", lambda: store)
    result = worker.run_evaluation_pipeline(
        goldens[:2], strategy_name="persisted", persist=True
    )
    assert "id" in result
    assert len(store.list_runs()) == 1


def test_run_evaluation_task_callable_directly(goldens):
    # Calling the task body directly (no broker) must work.
    result = worker.run_evaluation_task.run(goldens[:2], "direct", None)
    assert result["metrics"]["questions"] == 2


def test_pipeline_with_corpus(goldens, corpus):
    result = worker.run_evaluation_pipeline(
        goldens, strategy_name="with-corpus", corpus=corpus, persist=False
    )
    assert result["metrics"]["avg_hit_rate"] == 0.4
