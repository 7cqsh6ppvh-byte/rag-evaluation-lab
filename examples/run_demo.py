import os
import sys

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../src"))
)

from rag_lab.evals import (
    calculate_answer_groundedness,
    calculate_retrieval_hit_rate,
)
from rag_lab.generation import RAGAnswerGenerator
from rag_lab.reports import EvaluationReporter
from rag_lab.retrieval import MockVectorSearchEngine

HERMES_DOC = "Hermes is an agent framework featuring human approval gates."
CLICKHOUSE_DOC = (
    "ClickHouse is used for high-velocity telemetry event logs."
)


def main():
    corpus = [
        {"id": 1, "content": HERMES_DOC},
        {"id": 2, "content": CLICKHOUSE_DOC},
    ]

    search_engine = MockVectorSearchEngine(corpus)
    generator = RAGAnswerGenerator()
    reporter = EvaluationReporter()

    golden_set = [
        {
            "query": "Tell me about Hermes approvals",
            "gold_contexts": [HERMES_DOC],
        },
        {
            "query": "What database is used for telemetry logs?",
            "gold_contexts": [CLICKHOUSE_DOC],
        },
    ]

    results = []
    print("--- Executing RAG Eval Lab Golden Tests ---")
    for item in golden_set:
        retrieved = search_engine.query(item["query"])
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
    print(report)


if __name__ == "__main__":
    main()
