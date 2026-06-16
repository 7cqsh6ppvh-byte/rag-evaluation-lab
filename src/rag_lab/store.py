"""Eval-run persistence: in-memory (offline default) + SQLAlchemy-backed.

Both stores expose the same interface (``save_run``, ``list_runs``, ``get_run``) so the
API works identically whether a database is configured or not. The in-memory store is
the offline-first default used by tests and the demo; ``DatabaseEvalStore`` persists
runs to PostgreSQL (or SQLite in tests) and survives restarts.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from loguru import logger

from .models import EvalRunRow


def _summarize(run: Dict[str, Any]) -> Dict[str, Any]:
    """Extract the flat columns persisted for a run from its full payload."""
    metrics = run.get("metrics", {})
    telemetry = run.get("telemetry", {})
    return {
        "strategy": run.get("strategy", "default"),
        "questions": int(metrics.get("questions", 0)),
        "avg_hit_rate": float(metrics.get("avg_hit_rate", 0.0)),
        "avg_groundedness": float(metrics.get("avg_groundedness", 0.0)),
        "avg_citation_coverage": float(metrics.get("avg_citation_coverage", 0.0)),
        "estimated_cost_usd": float(telemetry.get("estimated_cost", 0.0)),
        "avg_latency_ms": float(telemetry.get("average_latency_ms", 0.0)),
        "config": run.get("config", {}),
    }


class InMemoryEvalStore:
    """Offline-first eval-run store backed by a dict."""

    def __init__(self) -> None:
        self._runs: Dict[str, Dict[str, Any]] = {}

    def save_run(self, run: Dict[str, Any]) -> str:
        """Persist a run dict (from ``EvalRun.to_dict()``); returns its id."""
        run_id = run.get("id") or uuid.uuid4().hex
        summary = _summarize(run)
        record = {
            "id": run_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            **summary,
            "payload": run,
        }
        self._runs[run_id] = record
        return run_id

    def list_runs(self) -> List[Dict[str, Any]]:
        """Return run summaries (newest first), without the heavy payload."""
        runs = sorted(self._runs.values(), key=lambda r: r["created_at"], reverse=True)
        return [{k: v for k, v in r.items() if k != "payload"} for r in runs]

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        """Return the full record (including payload) for ``run_id``."""
        return self._runs.get(run_id)


class DatabaseEvalStore:
    """SQLAlchemy-backed eval-run store using a session factory."""

    def __init__(self, session_factory: Any) -> None:
        self.session_factory = session_factory

    def _session(self):
        return next(self.session_factory())

    def save_run(self, run: Dict[str, Any]) -> str:
        summary = _summarize(run)
        session = self._session()
        try:
            row = EvalRunRow(
                strategy=summary["strategy"],
                questions=summary["questions"],
                avg_hit_rate=summary["avg_hit_rate"],
                avg_groundedness=summary["avg_groundedness"],
                avg_citation_coverage=summary["avg_citation_coverage"],
                estimated_cost_usd=summary["estimated_cost_usd"],
                avg_latency_ms=summary["avg_latency_ms"],
                config=summary["config"],
                payload=run,
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            return row.id
        except Exception as exc:
            session.rollback()
            logger.error(f"Failed to persist eval run: {exc}")
            raise
        finally:
            session.close()

    def list_runs(self) -> List[Dict[str, Any]]:
        session = self._session()
        try:
            rows = (
                session.query(EvalRunRow).order_by(EvalRunRow.created_at.desc()).all()
            )
            return [self._row_summary(r) for r in rows]
        finally:
            session.close()

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        session = self._session()
        try:
            row = session.get(EvalRunRow, run_id)
            if row is None:
                return None
            summary = self._row_summary(row)
            summary["payload"] = row.payload
            return summary
        finally:
            session.close()

    @staticmethod
    def _row_summary(row: EvalRunRow) -> Dict[str, Any]:
        return {
            "id": row.id,
            "created_at": (row.created_at.isoformat() if row.created_at else None),
            "strategy": row.strategy,
            "questions": row.questions,
            "avg_hit_rate": row.avg_hit_rate,
            "avg_groundedness": row.avg_groundedness,
            "avg_citation_coverage": row.avg_citation_coverage,
            "estimated_cost_usd": row.estimated_cost_usd,
            "avg_latency_ms": row.avg_latency_ms,
            "config": row.config,
        }
