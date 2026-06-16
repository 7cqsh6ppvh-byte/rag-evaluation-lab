"""Golden-question evaluation runner and strategy comparison.

Ties the pieces together: ingest a corpus (chunk -> embed -> store), run each golden
question through retrieval + answer generation, score it with the registered judges
(retrieval hit rate, answer groundedness, citation coverage), and aggregate into a run
report including latency + cost telemetry from ``shared_core.llmmetrics``.

``compare_strategies`` runs the *same* goldens under two retrieval configs (e.g.
different chunk sizes or chunk strategies) and diffs the per-metric scores so you can
see which configuration retrieves better. Everything is deterministic and offline by
default — no network, no DB, no API keys.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from shared_core.docparse import ChunkStrategy
from shared_core.evaljudge import get_judge

from .evals import JUDGE_NAMES
from .generation import RAGAnswerGenerator
from .ingestion import IngestionPipeline
from .retrieval import VectorSearchEngine

DATASETS_DIR = Path(__file__).resolve().parents[2] / "datasets"
GOLDEN_QUESTIONS = DATASETS_DIR / "golden_questions.jsonl"
SAMPLE_CORPUS_DIR = DATASETS_DIR / "sample_corpus"


@dataclass
class RetrievalConfig:
    """A retrieval configuration to evaluate (the lever in strategy comparison)."""

    name: str
    chunk_strategy: ChunkStrategy = ChunkStrategy.SEMANTIC
    chunk_size: int = 512
    overlap: int = 64
    top_k: int = 3

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "chunk_strategy": self.chunk_strategy.value,
            "chunk_size": self.chunk_size,
            "overlap": self.overlap,
            "top_k": self.top_k,
        }


@dataclass
class QuestionResult:
    """Per-question scoring outcome."""

    query: str
    hit_rate: float
    groundedness: float
    citation_coverage: float
    answer: str
    citations: List[str]
    retrieved: List[Dict[str, Any]]
    judges: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "hit_rate": self.hit_rate,
            "groundedness": self.groundedness,
            "citation_coverage": self.citation_coverage,
            "answer": self.answer,
            "citations": self.citations,
            "retrieved": self.retrieved,
            "judges": self.judges,
        }


@dataclass
class EvalRun:
    """Aggregate results of one evaluation run under one strategy."""

    strategy: str
    config: Dict[str, Any]
    results: List[QuestionResult]
    metrics: Dict[str, float]
    telemetry: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "strategy": self.strategy,
            "config": self.config,
            "results": [r.to_dict() for r in self.results],
            "metrics": self.metrics,
            "telemetry": self.telemetry,
        }


def load_golden_questions(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load golden questions from a JSONL (or fenced-JSONL markdown) file.

    Tolerates the documented dataset format where the JSONL lines live inside a
    ```jsonl fenced block in a markdown wrapper.
    """
    path = path or GOLDEN_QUESTIONS
    text = Path(path).read_text(encoding="utf-8")
    questions: List[Dict[str, Any]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            questions.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return questions


def load_sample_corpus(directory: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load the markdown sample corpus as ``{id, source, content}`` documents."""
    directory = directory or SAMPLE_CORPUS_DIR
    docs: List[Dict[str, Any]] = []
    for path in sorted(Path(directory).glob("*.md")):
        docs.append(
            {
                "id": path.stem,
                "source": path.name,
                "content": path.read_text(encoding="utf-8"),
            }
        )
    return docs


def _avg(values: Sequence[float]) -> float:
    return round(sum(values) / len(values), 6) if values else 0.0


class GoldenRunner:
    """Runs golden questions through the full RAG eval pipeline."""

    def __init__(
        self,
        *,
        generator: Optional[RAGAnswerGenerator] = None,
        api_keys: Optional[Dict[str, str]] = None,
        offline: bool = True,
    ) -> None:
        self.generator = generator or RAGAnswerGenerator(api_keys=api_keys)
        self.offline = offline

    def _score_question(
        self,
        query: str,
        gold_contexts: List[str],
        retrieved: List[Dict[str, Any]],
        answer: str,
        citations: List[str],
    ) -> QuestionResult:
        context = {
            "retrieved": retrieved,
            "gold_contexts": gold_contexts,
            "citations": citations,
        }
        judges: Dict[str, Dict[str, Any]] = {}
        for name in JUDGE_NAMES:
            judge = get_judge(name)
            result = asyncio.run(
                judge.evaluate(expected=None, actual=answer, context=context)
            )
            judges[name] = {
                "passed": result.passed,
                "score": round(result.score, 6),
                "reason": result.reason,
            }
        return QuestionResult(
            query=query,
            hit_rate=judges["retrieval_hit_rate"]["score"],
            groundedness=judges["answer_groundedness"]["score"],
            citation_coverage=judges["citation_coverage"]["score"],
            answer=answer,
            citations=citations,
            retrieved=retrieved,
            judges=judges,
        )

    def run(
        self,
        questions: Sequence[Dict[str, Any]],
        *,
        config: Optional[RetrievalConfig] = None,
        documents: Optional[Sequence[Dict[str, Any]]] = None,
        mocked_answers: Optional[Dict[str, str]] = None,
    ) -> EvalRun:
        """Run the goldens under one retrieval ``config`` and aggregate scores.

        ``documents`` is the corpus to ingest. When omitted, a corpus is synthesized
        from each question's gold contexts so the run is self-contained.
        ``mocked_answers`` maps a query to a forced answer string (keeps runs offline
        and deterministic when exercising the LLM generation path).
        """
        config = config or RetrievalConfig(name="default")
        engine = VectorSearchEngine(offline=self.offline)
        pipeline = IngestionPipeline(
            engine,
            strategy=config.chunk_strategy,
            chunk_size=config.chunk_size,
            overlap=config.overlap,
        )
        corpus = (
            list(documents)
            if documents is not None
            else _corpus_from_questions(questions)
        )
        pipeline.ingest(corpus)

        results: List[QuestionResult] = []
        for item in questions:
            query = item["query"]
            gold = item.get("gold_contexts", [])
            retrieved = engine.query(query, k=config.top_k)
            mocked = (mocked_answers or {}).get(query)
            if mocked is not None:
                gen = self.generator.generate_answer_llm(
                    query, retrieved, mocked_response=mocked
                )
            else:
                gen = self.generator.generate_answer(query, retrieved)
            answer = gen["answer"]
            citations = gen.get("citations", [])
            results.append(
                self._score_question(query, gold, retrieved, answer, citations)
            )

        metrics = {
            "avg_hit_rate": _avg([r.hit_rate for r in results]),
            "avg_groundedness": _avg([r.groundedness for r in results]),
            "avg_citation_coverage": _avg([r.citation_coverage for r in results]),
            "questions": len(results),
        }
        return EvalRun(
            strategy=config.name,
            config=config.to_dict(),
            results=results,
            metrics=metrics,
            telemetry=self.generator.metrics.summary(),
        )


def _corpus_from_questions(
    questions: Sequence[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Build a minimal corpus from the gold contexts of each question."""
    corpus: List[Dict[str, Any]] = []
    for i, item in enumerate(questions):
        for j, gold in enumerate(item.get("gold_contexts", [])):
            corpus.append(
                {"id": f"{item.get('id', i)}-{j}", "source": "goldens", "content": gold}
            )
    return corpus


@dataclass
class StrategyComparison:
    """Diff of the same goldens evaluated under two retrieval configs."""

    baseline: Dict[str, Any]
    candidate: Dict[str, Any]
    deltas: Dict[str, float]
    winner: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "baseline": self.baseline,
            "candidate": self.candidate,
            "deltas": self.deltas,
            "winner": self.winner,
        }


def compare_strategies(
    questions: Sequence[Dict[str, Any]],
    config_a: RetrievalConfig,
    config_b: RetrievalConfig,
    *,
    documents: Optional[Sequence[Dict[str, Any]]] = None,
    runner: Optional[GoldenRunner] = None,
) -> StrategyComparison:
    """Run goldens under two configs and diff their aggregate metrics."""
    runner = runner or GoldenRunner()
    run_a = runner.run(questions, config=config_a, documents=documents)
    run_b = runner.run(questions, config=config_b, documents=documents)

    metric_keys = ("avg_hit_rate", "avg_groundedness", "avg_citation_coverage")
    deltas = {
        key: round(run_b.metrics[key] - run_a.metrics[key], 6) for key in metric_keys
    }
    score_a = sum(run_a.metrics[k] for k in metric_keys)
    score_b = sum(run_b.metrics[k] for k in metric_keys)
    if score_b > score_a:
        winner = config_b.name
    elif score_a > score_b:
        winner = config_a.name
    else:
        winner = "tie"
    return StrategyComparison(
        baseline=run_a.to_dict(),
        candidate=run_b.to_dict(),
        deltas=deltas,
        winner=winner,
    )
