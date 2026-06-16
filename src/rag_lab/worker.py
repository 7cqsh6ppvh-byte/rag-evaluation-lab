"""Celery worker with real RAG-evaluation domain tasks.

Built via ``shared_core.tasks.create_celery_app`` and importable without a running
broker (the broker URL is only contacted when a worker actually starts or a task is
dispatched). Tasks run the full golden-question evaluation pipeline and persist the
result to the active eval store (DB-backed when available, else in-memory), mirroring
the ``POST /eval/run`` endpoint so evaluations can run asynchronously on a schedule.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from shared_core.docparse import ChunkStrategy
from shared_core.tasks import create_celery_app

from .config import AppConfig

config = AppConfig()
celery_app = create_celery_app(
    config.APP_NAME,
    broker_url=config.CELERY_BROKER_URL,
    backend_url=config.CELERY_RESULT_BACKEND,
)


def _resolve_store():
    """Return the active eval store: DB-backed when available, else in-memory."""
    from . import db as db_module

    db_module.check_db()
    return db_module.build_store()


def run_evaluation_pipeline(
    golden_queries: List[Dict[str, Any]],
    strategy_name: str = "default",
    corpus: Optional[List[Dict[str, Any]]] = None,
    *,
    chunk_strategy: str = "semantic",
    chunk_size: int = 512,
    persist: bool = True,
) -> Dict[str, Any]:
    """Pure helper: run the eval pipeline and persist the result.

    Importable and testable with no broker and no database.
    """
    from .reports import EvaluationReporter
    from .runner import GoldenRunner, RetrievalConfig

    runner = GoldenRunner()
    cfg = RetrievalConfig(
        name=strategy_name,
        chunk_strategy=ChunkStrategy(chunk_strategy),
        chunk_size=chunk_size,
    )
    run = runner.run(golden_queries, config=cfg, documents=corpus)
    payload = run.to_dict()
    payload["report"] = EvaluationReporter().generate_run_report(payload)
    if persist:
        try:
            store = _resolve_store()
            payload["id"] = store.save_run(payload)
        except Exception:  # noqa: BLE001 - persistence is best-effort in the worker
            pass
    return payload


@celery_app.task(name="rag_lab.run_evaluation_task")
def run_evaluation_task(
    golden_queries: List[Dict[str, Any]],
    strategy_name: str = "default",
    corpus: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Async task: run the full evaluation pipeline against a strategy and persist."""
    return run_evaluation_pipeline(golden_queries, strategy_name, corpus)
