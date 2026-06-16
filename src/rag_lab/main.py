"""FastAPI application for the RAG Evaluation Lab.

Offline-first: boots and serves with no database (in-memory eval store), no Redis, and
no API keys. When a database is reachable, eval runs persist to PostgreSQL via the
``db_available`` probe in :mod:`rag_lab.db`. Exposes everything a dashboard needs:
ingestion, single-query RAG, golden-question evaluation runs, run history, run detail,
and strategy comparison.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from shared_core.docparse import ChunkStrategy
from shared_core.errors import BaseApplicationError, application_error_handler
from shared_core.logging import RequestLoggingMiddleware, setup_logging
from shared_core.redis import RedisManager

from . import db as db_module
from .config import AppConfig
from .generation import RAGAnswerGenerator
from .ingestion import IngestionPipeline
from .reports import EvaluationReporter
from .retrieval import VectorSearchEngine
from .runner import GoldenRunner, RetrievalConfig, compare_strategies

config = AppConfig()
setup_logging(level=config.LOG_LEVEL, service_name=config.APP_NAME)

# Offline-first defaults; the lifespan probe swaps in a DB store when reachable.
store: Any = db_module.InMemoryEvalStore()
db_manager: Any = None
redis_manager = RedisManager(config.REDIS_URL)

# A process-wide retrieval engine + generator for ad-hoc /ingest and /query.
retrieval_engine = VectorSearchEngine(offline=True)
generator = RAGAnswerGenerator()
reporter = EvaluationReporter()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Probe the database on startup and select the persistence backend."""
    global store, db_manager
    db_module.check_db()
    if db_module.db_available:
        db_manager = db_module.db_manager
        store = db_module.build_store()
    yield


app = FastAPI(
    title=config.APP_NAME,
    version="1.0.0",
    description=(
        "RAG quality measurement harness: ingestion, retrieval, golden-question "
        "evaluation (hit rate, groundedness, citation coverage), strategy "
        "comparison, and a CI regression gate."
    ),
    lifespan=lifespan,
)
app.add_exception_handler(BaseApplicationError, application_error_handler)
app.add_middleware(RequestLoggingMiddleware)


# --------------------------------------------------------------------------- #
# Request models                                                               #
# --------------------------------------------------------------------------- #


class Document(BaseModel):
    content: str
    id: Optional[str] = None
    source: Optional[str] = None


class IngestRequest(BaseModel):
    documents: List[Document]
    strategy: str = "semantic"
    chunk_size: int = Field(default=512, gt=0)
    overlap: int = Field(default=64, ge=0)
    reset: bool = True


class QueryRequest(BaseModel):
    query: str
    k: int = Field(default=3, gt=0)
    use_llm: bool = False
    mocked_response: Optional[str] = None


class GoldenQueryItem(BaseModel):
    query: str
    gold_contexts: List[str] = []
    id: Optional[str] = None


class StrategyConfig(BaseModel):
    name: str = "default"
    chunk_strategy: str = "semantic"
    chunk_size: int = Field(default=512, gt=0)
    overlap: int = Field(default=64, ge=0)
    top_k: int = Field(default=3, gt=0)


class EvalRequest(BaseModel):
    queries: List[GoldenQueryItem]
    strategy_name: str = "default"
    corpus: List[Dict[str, Any]] = []
    config: Optional[StrategyConfig] = None
    persist: bool = True


class CompareRequest(BaseModel):
    queries: List[GoldenQueryItem]
    corpus: List[Dict[str, Any]] = []
    config_a: StrategyConfig
    config_b: StrategyConfig


def _chunk_strategy(value: str) -> ChunkStrategy:
    """Resolve a chunk-strategy name, raising a typed 400 on an unknown value."""
    try:
        return ChunkStrategy(value)
    except ValueError as exc:
        from shared_core.errors import ValidationError

        valid = ", ".join(s.value for s in ChunkStrategy)
        raise ValidationError(
            f"Unknown chunk strategy '{value}'. Valid options: {valid}."
        ) from exc


def _to_config(cfg: Optional[StrategyConfig], fallback_name: str) -> RetrievalConfig:
    if cfg is None:
        return RetrievalConfig(name=fallback_name)
    return RetrievalConfig(
        name=cfg.name,
        chunk_strategy=_chunk_strategy(cfg.chunk_strategy),
        chunk_size=cfg.chunk_size,
        overlap=cfg.overlap,
        top_k=cfg.top_k,
    )


# --------------------------------------------------------------------------- #
# Endpoints                                                                    #
# --------------------------------------------------------------------------- #


@app.post("/ingest")
def ingest(req: IngestRequest):
    """Chunk, embed, and index documents into the process retrieval engine."""
    if req.reset:
        retrieval_engine.clear()
    pipeline = IngestionPipeline(
        retrieval_engine,
        strategy=_chunk_strategy(req.strategy),
        chunk_size=req.chunk_size,
        overlap=req.overlap,
    )
    docs = [d.model_dump(exclude_none=True) for d in req.documents]
    result = pipeline.ingest(docs)
    return {
        "status": "ingested",
        **result.to_dict(),
        "total_chunks": retrieval_engine.count(),
    }


@app.post("/query")
def query_rag(req: QueryRequest):
    """Retrieve chunks for a query and generate a grounded answer."""
    retrieved = retrieval_engine.query(req.query, k=req.k)
    if req.use_llm or req.mocked_response is not None:
        out = generator.generate_answer_llm(
            req.query, retrieved, mocked_response=req.mocked_response
        )
    else:
        out = generator.generate_answer(req.query, retrieved)
    return {
        "query": req.query,
        "answer": out["answer"],
        "citations": out["citations"],
        "retrieved_chunks": retrieved,
        "telemetry": out.get("telemetry"),
    }


@app.post("/eval/run")
def run_evaluation(req: EvalRequest):
    """Run the golden questions through the eval pipeline and optionally persist.

    When no queries are supplied, fall back to the bundled golden dataset + sample
    corpus (as GET /eval/compare does) so a dashboard "Run eval" with an empty body
    evaluates the real goldens instead of persisting an empty, all-zero run.
    """
    from .runner import load_golden_questions, load_sample_corpus

    questions = [q.model_dump(exclude_none=True) for q in req.queries]
    documents = req.corpus if req.corpus else None
    if not questions:
        questions = load_golden_questions()
        if documents is None:
            documents = load_sample_corpus()
    config_obj = _to_config(req.config, req.strategy_name)
    if req.config is None:
        config_obj.name = req.strategy_name
    runner = GoldenRunner()
    run = runner.run(questions, config=config_obj, documents=documents)
    payload = run.to_dict()
    payload["report"] = reporter.generate_run_report(payload)
    if req.persist:
        run_id = store.save_run(payload)
        payload["id"] = run_id
    return payload


@app.post("/eval/run/async")
def run_evaluation_async(req: EvalRequest):
    """Dispatch an evaluation run to the Celery worker (requires a broker)."""
    from .worker import run_evaluation_task

    questions = [q.model_dump(exclude_none=True) for q in req.queries]
    config_obj = _to_config(req.config, req.strategy_name)
    task = run_evaluation_task.delay(questions, config_obj.name, req.corpus or None)
    return {"task_id": task.id, "status": "queued"}


@app.get("/eval/results")
def list_results():
    """List persisted evaluation-run summaries (newest first)."""
    return {"runs": store.list_runs()}


@app.get("/eval/results/{run_id}")
def get_result(run_id: str):
    """Fetch the full payload of a single persisted evaluation run."""
    run = store.get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")
    return run


@app.get("/eval/compare")
def compare(strategy_a: str = "semantic", strategy_b: str = "fixed"):
    """Compare the bundled golden questions under two built-in retrieval strategies.

    Uses the project's golden dataset + sample corpus so a dashboard can render a
    chunk-strategy A/B with no request body.
    """
    from .runner import load_golden_questions, load_sample_corpus

    questions = load_golden_questions()
    corpus = load_sample_corpus()
    config_a = RetrievalConfig(
        name=strategy_a, chunk_strategy=_chunk_strategy(strategy_a)
    )
    config_b = RetrievalConfig(
        name=strategy_b, chunk_strategy=_chunk_strategy(strategy_b)
    )
    comparison = compare_strategies(questions, config_a, config_b, documents=corpus)
    return comparison.to_dict()


@app.post("/eval/compare")
def compare_post(req: CompareRequest):
    """Compare two caller-supplied retrieval configs over supplied goldens/corpus."""
    questions = [q.model_dump(exclude_none=True) for q in req.queries]
    documents = req.corpus if req.corpus else None
    comparison = compare_strategies(
        questions,
        _to_config(req.config_a, "a"),
        _to_config(req.config_b, "b"),
        documents=documents,
    )
    return comparison.to_dict()


@app.get("/health")
def health_check():
    """Service health, probing database and Redis connectivity.

    In offline mode (no database manager) reports the database offline + degraded
    rather than failing — the service still serves evals from the in-memory store.
    """
    if db_manager is None:
        try:
            redis_healthy = redis_manager.ping()
        except Exception:
            redis_healthy = False
        return {
            "status": "degraded",
            "service": config.APP_NAME,
            "dependencies": {
                "database": "offline",
                "redis": "online" if redis_healthy else "offline",
            },
        }
    from shared_core.health import check_health

    return check_health(db_manager, redis_manager, config.APP_NAME)


def main():
    """Run the development server."""
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
