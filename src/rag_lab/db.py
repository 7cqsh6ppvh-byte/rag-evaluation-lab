"""Database availability probe and eval-store selection.

On startup we probe the configured database with a short connect timeout; if reachable,
eval runs persist to PostgreSQL via ``DatabaseEvalStore`` and survive restarts. If the
database is unavailable — or its driver is not installed, the offline-first default for
tests and the demo — we transparently fall back to ``InMemoryEvalStore`` so the service
runs with NO database.

The ``DatabaseManager`` (and thus the DB-driver import) is created lazily inside
``check_db`` so merely importing this module never requires a Postgres driver.
"""

from __future__ import annotations

from typing import Any, Optional

from loguru import logger
from sqlalchemy import text

from .config import AppConfig
from .store import DatabaseEvalStore, InMemoryEvalStore

config = AppConfig()

db_manager: Any = None  # lazily constructed in check_db()
db_available: bool = False


def _get_manager() -> Any:
    """Lazily build the shared DatabaseManager (imports the DB driver)."""
    global db_manager
    if db_manager is None:
        from shared_core.database import DatabaseManager

        url = config.DATABASE_URL
        kwargs: dict = {}
        if "sqlite" not in url and "postgresql" in url:
            # Bound how long we wait for a pooled connection so an unreachable DB
            # fails fast and we fall back to the in-memory store (DB_POOL_TIMEOUT).
            kwargs["pool_timeout"] = config.DB_POOL_TIMEOUT
        db_manager = DatabaseManager(url, **kwargs)
    return db_manager


def check_db() -> bool:
    """Probe database connectivity and cache the result in ``db_available``.

    Returns ``False`` (and logs a warning) if the driver is missing or the database
    is unreachable, so callers fall back to the in-memory store.
    """
    global db_available
    try:
        manager = _get_manager()
        with manager.SessionLocal() as session:
            session.execute(text("SELECT 1"))
        manager.create_tables()
        db_available = True
        logger.info("Database connected — eval runs will persist to PostgreSQL.")
    except Exception as exc:  # noqa: BLE001 - offline fallback is intentional
        db_available = False
        logger.warning(
            "Database unavailable — falling back to in-memory eval store: {}", exc
        )
    return db_available


def build_store(in_memory_fallback: Optional[InMemoryEvalStore] = None):
    """Return the active eval store based on the last probe result."""
    if db_available and db_manager is not None:
        return DatabaseEvalStore(db_manager.get_session)
    return in_memory_fallback or InMemoryEvalStore()
