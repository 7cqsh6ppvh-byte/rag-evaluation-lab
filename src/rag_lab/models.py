"""SQLAlchemy ORM models for persisted evaluation runs.

Built on ``shared_core.database`` mixins (UUID PK + created/updated timestamps). An
``EvalRunRow`` stores the aggregate metrics + strategy config for a run, with the full
per-question payload kept as JSON for round-tripping back into the API.
"""

from shared_core.database import Base, TimestampMixin, UUIDMixin
from sqlalchemy import JSON, Column, Float, Integer, String


class EvalRunRow(Base, UUIDMixin, TimestampMixin):
    """One persisted evaluation run."""

    __tablename__ = "eval_runs"

    strategy = Column(String(100), nullable=False, index=True)
    questions = Column(Integer, nullable=False, default=0)
    avg_hit_rate = Column(Float, nullable=False, default=0.0)
    avg_groundedness = Column(Float, nullable=False, default=0.0)
    avg_citation_coverage = Column(Float, nullable=False, default=0.0)
    estimated_cost_usd = Column(Float, nullable=False, default=0.0)
    avg_latency_ms = Column(Float, nullable=False, default=0.0)
    config = Column(JSON, nullable=False, default=dict)
    payload = Column(JSON, nullable=False, default=dict)
