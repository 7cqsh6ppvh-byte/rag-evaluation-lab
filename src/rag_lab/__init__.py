"""RAG Evaluation Lab — retrieval + answer-quality measurement harness.

Offline-first: real semantic retrieval over ``shared_core.vectorstore`` +
``shared_core.embeddings`` (hash fallback by default), golden-question scoring via
``shared_core.evaljudge`` judges, strategy comparison, a CI regression gate, and
DB-or-in-memory run persistence — all runnable with no network, DB, or API keys.
"""

from .evals import (
    AnswerGroundednessJudge,
    CitationCoverageJudge,
    RetrievalHitRateJudge,
    calculate_answer_groundedness,
    calculate_citation_coverage,
    calculate_retrieval_hit_rate,
)
from .gate import GateResult, check_regression, load_baseline, save_baseline
from .generation import RAGAnswerGenerator
from .ingestion import IngestionPipeline, IngestionResult, chunk_documents
from .reports import EvaluationReporter
from .retrieval import MockVectorSearchEngine, VectorSearchEngine
from .runner import (
    EvalRun,
    GoldenRunner,
    RetrievalConfig,
    StrategyComparison,
    compare_strategies,
    load_golden_questions,
    load_sample_corpus,
)
from .store import DatabaseEvalStore, InMemoryEvalStore

__all__ = [
    "AnswerGroundednessJudge",
    "CitationCoverageJudge",
    "RetrievalHitRateJudge",
    "calculate_answer_groundedness",
    "calculate_citation_coverage",
    "calculate_retrieval_hit_rate",
    "GateResult",
    "check_regression",
    "load_baseline",
    "save_baseline",
    "RAGAnswerGenerator",
    "IngestionPipeline",
    "IngestionResult",
    "chunk_documents",
    "EvaluationReporter",
    "MockVectorSearchEngine",
    "VectorSearchEngine",
    "EvalRun",
    "GoldenRunner",
    "RetrievalConfig",
    "StrategyComparison",
    "compare_strategies",
    "load_golden_questions",
    "load_sample_corpus",
    "DatabaseEvalStore",
    "InMemoryEvalStore",
]
