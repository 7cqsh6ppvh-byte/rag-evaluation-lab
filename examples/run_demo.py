"""End-to-end demo of the RAG Evaluation Lab — fully offline, no keys, no DB.

Walks the whole pipeline:
  1. Ingest the sample corpus (chunk -> embed -> store).
  2. Run an ad-hoc RAG query.
  3. Run the golden questions and score them (hit rate, groundedness, citations).
  4. Compare two chunking strategies (semantic vs fixed).
  5. Run the CI regression gate against the saved baseline.
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

from shared_core.docparse import ChunkStrategy

from rag_lab.gate import check_regression, load_baseline
from rag_lab.generation import RAGAnswerGenerator
from rag_lab.ingestion import IngestionPipeline
from rag_lab.reports import EvaluationReporter
from rag_lab.retrieval import VectorSearchEngine
from rag_lab.runner import (
    GoldenRunner,
    RetrievalConfig,
    compare_strategies,
    load_golden_questions,
    load_sample_corpus,
)


def main() -> int:
    print("=" * 70)
    print("RAG Evaluation Lab - end-to-end demo (offline, deterministic)")
    print("=" * 70)

    questions = load_golden_questions()
    corpus = load_sample_corpus()
    print(f"\nLoaded {len(questions)} golden questions and {len(corpus)} documents.")

    # 1. Ingestion -----------------------------------------------------------
    engine = VectorSearchEngine(offline=True)
    pipeline = IngestionPipeline(engine, strategy=ChunkStrategy.SEMANTIC)
    result = pipeline.ingest(corpus)
    print("\n--- 1. Ingestion ---")
    print(
        f"documents={result.documents} chunks={result.chunks} "
        f"duplicates_removed={result.duplicates_removed} indexed={result.indexed}"
    )

    # 2. Ad-hoc query --------------------------------------------------------
    print("\n--- 2. Ad-hoc RAG query ---")
    gen = RAGAnswerGenerator()
    retrieved = engine.query("How does vector search work?", k=3)
    answer = gen.generate_answer("How does vector search work?", retrieved)
    print(
        f"top chunk (score={retrieved[0]['score']}): {retrieved[0]['content'][:70]}..."
    )
    print(f"answer: {answer['answer'][:90]}...")

    # 3. Golden-question evaluation -----------------------------------------
    print("\n--- 3. Golden-question evaluation (semantic chunking) ---")
    run = GoldenRunner().run(
        questions, config=RetrievalConfig(name="semantic"), documents=corpus
    )
    print(EvaluationReporter().generate_run_report(run.to_dict()))

    # 4. Strategy comparison -------------------------------------------------
    print("--- 4. Strategy comparison: semantic vs fixed ---")
    comparison = compare_strategies(
        questions,
        RetrievalConfig(name="semantic", chunk_strategy=ChunkStrategy.SEMANTIC),
        RetrievalConfig(name="fixed", chunk_strategy=ChunkStrategy.FIXED),
        documents=corpus,
    )
    print(f"winner: {comparison.winner}")
    print(f"deltas (candidate - baseline): {comparison.deltas}")

    # 5. CI regression gate --------------------------------------------------
    print("\n--- 5. CI regression gate (vs saved baseline) ---")
    baseline = load_baseline()
    gate = check_regression(run.metrics, baseline, threshold=0.05)
    print(f"baseline: {baseline}")
    print(f"gate passed: {gate.passed} (exit_code={gate.exit_code})")
    if gate.regressions:
        for reg in gate.regressions:
            print(f"  REGRESSION {reg.metric}: {reg.baseline} -> {reg.current}")

    print("\nDemo complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
