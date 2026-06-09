from fastapi import FastAPI
from pydantic import BaseModel
from shared_core.database import DatabaseManager
from shared_core.errors import BaseApplicationError, application_error_handler
from shared_core.health import check_health
from shared_core.logging import setup_logging
from shared_core.redis import RedisManager

from .config import AppConfig
from .evals import calculate_answer_groundedness, calculate_retrieval_hit_rate
from .generation import RAGAnswerGenerator
from .reports import EvaluationReporter
from .retrieval import MockVectorSearchEngine
from .worker import run_evaluation_task

config = AppConfig()
setup_logging(level=config.LOG_LEVEL, service_name=config.APP_NAME)

app = FastAPI(title=config.APP_NAME, version="0.1.0")
db_manager = DatabaseManager(
    config.DATABASE_URL,
    pool_size=config.DB_POOL_SIZE,
    max_overflow=config.DB_MAX_OVERFLOW,
    pool_timeout=config.DB_POOL_TIMEOUT,
)
redis_manager = RedisManager(config.REDIS_URL)

app.add_exception_handler(BaseApplicationError, application_error_handler)

retrieval_engine = MockVectorSearchEngine([])
generator = RAGAnswerGenerator()
reporter = EvaluationReporter()


class GoldenQueryItem(BaseModel):
    query: str
    gold_contexts: list[str] = []


class EvalRequest(BaseModel):
    queries: list[GoldenQueryItem]
    strategy_name: str = "default"
    corpus: list[dict] = []


class QueryRequest(BaseModel):
    query: str
    k: int = 3


@app.post("/eval/run")
def run_evaluation(req: EvalRequest):
    results = []
    corpus = req.corpus if req.corpus else [
        {"id": i, "content": q.gold_contexts[0] if q.gold_contexts else ""}
        for i, q in enumerate(req.queries)
    ]
    engine = MockVectorSearchEngine(corpus)

    for item in req.queries:
        retrieved = engine.query(item.query, k=req.k if hasattr(req, 'k') else 2)
        out = generator.generate_answer(item.query, retrieved)
        hit_rate = calculate_retrieval_hit_rate(
            retrieved, item.gold_contexts
        )
        groundedness = calculate_answer_groundedness(
            out["answer"], retrieved
        )
        results.append({
            "query": item.query,
            "hit_rate": hit_rate,
            "groundedness": groundedness,
            "citations": out["citations"],
        })

    report = reporter.generate_report(results)
    return {
        "strategy": req.strategy_name,
        "results": results,
        "report": report,
    }


@app.post("/eval/run/async")
def run_evaluation_async(req: EvalRequest):
    queries_dicts = [
        {"query": q.query, "gold_contexts": q.gold_contexts}
        for q in req.queries
    ]
    task = run_evaluation_task.delay(queries_dicts, req.strategy_name)
    return {"task_id": task.id, "status": "queued"}


@app.post("/query")
def query_rag(req: QueryRequest):
    retrieved = retrieval_engine.query(req.query, k=req.k)
    answer = generator.generate_answer(req.query, retrieved)
    return {
        "query": req.query,
        "answer": answer["answer"],
        "citations": answer["citations"],
        "retrieved_chunks": retrieved,
    }


@app.get("/health")
def health_check():
    return check_health(db_manager, redis_manager, config.APP_NAME)
