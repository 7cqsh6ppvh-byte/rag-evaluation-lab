from shared_core.tasks import create_celery_app

from .config import AppConfig

config = AppConfig()
celery_app = create_celery_app(
    config.APP_NAME,
    broker_url=config.CELERY_BROKER_URL,
    backend_url=config.CELERY_RESULT_BACKEND,
)


@celery_app.task
def run_evaluation_task(
    golden_queries: list[dict], strategy_name: str
) -> dict:
    """Async task: run full evaluation pipeline against a strategy."""
    from .evals import calculate_answer_groundedness, calculate_retrieval_hit_rate
    from .generation import RAGAnswerGenerator
    from .reports import EvaluationReporter
    from .retrieval import MockVectorSearchEngine

    corpus = [
        {
            "id": i,
            "content": q.get("gold_contexts", [""])[0],
        }
        for i, q in enumerate(golden_queries)
    ]

    engine = MockVectorSearchEngine(corpus)
    generator = RAGAnswerGenerator()
    reporter = EvaluationReporter()
    results = []

    for item in golden_queries:
        retrieved = engine.query(item["query"])
        out = generator.generate_answer(item["query"], retrieved)
        hit_rate = calculate_retrieval_hit_rate(
            retrieved, item["gold_contexts"]
        )
        groundedness = calculate_answer_groundedness(
            out["answer"], retrieved
        )
        results.append(
            {
                "query": item["query"],
                "hit_rate": hit_rate,
                "groundedness": groundedness,
                "citations": out["citations"],
            }
        )

    report = reporter.generate_report(results)
    return {
        "strategy": strategy_name,
        "results": results,
        "report": report,
    }
