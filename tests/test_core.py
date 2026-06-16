"""End-to-end integration test of the full RAG evaluation flow (offline)."""

from rag_lab.gate import check_regression
from rag_lab.generation import RAGAnswerGenerator
from rag_lab.ingestion import IngestionPipeline
from rag_lab.retrieval import VectorSearchEngine
from rag_lab.runner import GoldenRunner, RetrievalConfig
from rag_lab.store import InMemoryEvalStore


def test_full_pipeline_ingest_query_eval_persist_gate(goldens, corpus):
    """Ingest -> query -> evaluate -> persist -> regression-gate in one flow."""
    # 1. Ingest the corpus into a real vector search engine.
    engine = VectorSearchEngine(offline=True)
    ingest_result = IngestionPipeline(engine).ingest(corpus)
    assert ingest_result.indexed == engine.count() > 0

    # 2. Ad-hoc retrieval + generation.
    retrieved = engine.query("How does vector search work?", k=3)
    assert retrieved
    answer = RAGAnswerGenerator().generate_answer("vector search", retrieved)
    assert answer["citations"]

    # 3. Full golden-question evaluation.
    run = GoldenRunner().run(
        goldens, config=RetrievalConfig(name="semantic"), documents=corpus
    )
    assert run.metrics["questions"] == 10

    # 4. Persist the run and read it back.
    store = InMemoryEvalStore()
    run_id = store.save_run(run.to_dict())
    fetched = store.get_run(run_id)
    assert fetched["payload"]["metrics"] == run.metrics

    # 5. Regression gate against the run's own metrics passes (no drop).
    gate = check_regression(run.metrics, run.metrics, threshold=0.05)
    assert gate.passed is True
    assert gate.exit_code == 0
