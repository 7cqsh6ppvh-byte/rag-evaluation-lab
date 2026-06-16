"""RAG evaluation metrics: golden baselines + ``shared_core.evaljudge`` judges.

Two layers live here:

1. **Golden baselines** — ``calculate_retrieval_hit_rate`` and
   ``calculate_answer_groundedness`` preserve the *exact* original numeric behavior.
   They are the regression anchors: golden-output tests pin their values so a swap to
   the shared judges can never silently change scores.

2. **Judges** — ``RetrievalHitRateJudge``, ``AnswerGroundednessJudge`` and
   ``CitationCoverageJudge`` are :class:`shared_core.evaljudge.Judge` subclasses,
   registered in the shared registry. They wrap the baseline functions (and reuse
   the shared ``CitationJudge`` / ``SemanticMatchJudge`` where it helps) so the same
   numbers are produced through the uniform ``JudgeResult`` interface used across the
   workspace.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from shared_core.evaljudge import (
    CitationJudge,
    Judge,
    JudgeResult,
    register_judge,
)

# --------------------------------------------------------------------------- #
# Golden baseline functions — behavior preserved verbatim from the original.   #
# --------------------------------------------------------------------------- #


def calculate_retrieval_hit_rate(
    retrieved: List[Dict], gold_references: List[str]
) -> float:
    """Measures if the correct gold context was fetched."""
    if not gold_references:
        return 1.0
    hits = 0
    for gold in gold_references:
        for ret in retrieved:
            if gold.lower() in ret["content"].lower():
                hits += 1
                break
    return hits / len(gold_references)


def calculate_answer_groundedness(answer: str, retrieved: List[Dict]) -> float:
    """Estimates groundedness (hallucination reduction score)."""
    words = answer.lower().split()
    source_pool = " ".join([r["content"].lower() for r in retrieved])
    matched = sum(1 for w in words if w in source_pool or len(w) < 4)
    return matched / len(words) if words else 1.0


def calculate_citation_coverage(citations: List[str], retrieved: List[Dict]) -> float:
    """Fraction of citations that map back to a retrieved chunk's content.

    A citation "covers" a retrieved chunk when the (truncated) citation string is a
    prefix/substring of that chunk's content — i.e. the answer's citations are
    traceable to the sources actually retrieved.
    """
    if not retrieved:
        return 0.0
    if not citations:
        return 0.0
    sources = [r["content"].lower() for r in retrieved]
    covered = 0
    for citation in citations:
        snippet = citation.lower().strip()
        if snippet and any(snippet in source for source in sources):
            covered += 1
    return covered / len(citations)


# --------------------------------------------------------------------------- #
# evaljudge.Judge subclasses — same numbers, uniform JudgeResult interface.     #
# --------------------------------------------------------------------------- #


def _ctx(context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return context or {}


@register_judge("retrieval_hit_rate")
class RetrievalHitRateJudge(Judge):
    """Judge wrapping :func:`calculate_retrieval_hit_rate`.

    ``context`` must carry ``retrieved`` (list of chunk dicts) and ``gold_contexts``
    (list of gold reference strings). ``passed`` is ``score >= threshold``.
    """

    name = "retrieval_hit_rate"

    def __init__(self, threshold: float = 0.5) -> None:
        self.threshold = threshold

    async def evaluate(self, *, expected=None, actual="", context=None) -> JudgeResult:
        ctx = _ctx(context)
        retrieved = ctx.get("retrieved", [])
        gold = ctx.get("gold_contexts", [])
        score = calculate_retrieval_hit_rate(retrieved, gold)
        return JudgeResult(
            passed=score >= self.threshold,
            score=max(0.0, min(1.0, score)),
            judge=self.name,
            reason=f"hit_rate={score:.3f} over {len(gold)} gold context(s)",
            metadata={"gold_count": len(gold), "retrieved_count": len(retrieved)},
        )


@register_judge("answer_groundedness")
class AnswerGroundednessJudge(Judge):
    """Judge wrapping :func:`calculate_answer_groundedness`.

    Scores ``actual`` (the generated answer) against ``context["retrieved"]``.
    """

    name = "answer_groundedness"

    def __init__(self, threshold: float = 0.7) -> None:
        self.threshold = threshold

    async def evaluate(self, *, expected=None, actual="", context=None) -> JudgeResult:
        ctx = _ctx(context)
        retrieved = ctx.get("retrieved", [])
        score = calculate_answer_groundedness(actual, retrieved)
        return JudgeResult(
            passed=score >= self.threshold,
            score=max(0.0, min(1.0, score)),
            judge=self.name,
            reason=f"groundedness={score:.3f}",
            metadata={"retrieved_count": len(retrieved)},
        )


@register_judge("citation_coverage")
class CitationCoverageJudge(Judge):
    """Judge measuring how many of the answer's citations trace to retrieved chunks.

    Reuses :class:`shared_core.evaljudge.CitationJudge` to confirm the answer carries
    citation markers at all, then computes a coverage fraction via
    :func:`calculate_citation_coverage`. ``context`` carries ``citations`` and
    ``retrieved``.
    """

    name = "citation_coverage"

    def __init__(self, threshold: float = 0.5, min_citations: int = 1) -> None:
        self.threshold = threshold
        self._presence = CitationJudge(min_citations=min_citations)

    async def evaluate(self, *, expected=None, actual="", context=None) -> JudgeResult:
        ctx = _ctx(context)
        citations = ctx.get("citations", [])
        retrieved = ctx.get("retrieved", [])
        # Reuse the shared citation-presence judge against a synthetic [n] string so
        # answers without any citations are flagged regardless of coverage math.
        markers = " ".join(f"[{i + 1}]" for i in range(len(citations)))
        presence = await self._presence.evaluate(
            expected=None, actual=markers, context=context
        )
        coverage = calculate_citation_coverage(citations, retrieved)
        passed = presence.passed and coverage >= self.threshold
        return JudgeResult(
            passed=passed,
            score=max(0.0, min(1.0, coverage)),
            judge=self.name,
            reason=(
                f"coverage={coverage:.3f}, citations={len(citations)}, "
                f"has_markers={presence.passed}"
            ),
            metadata={
                "citation_count": len(citations),
                "has_markers": presence.passed,
            },
        )


# Ordered set of the project's judge names, for runners that want all of them.
JUDGE_NAMES = (
    "retrieval_hit_rate",
    "answer_groundedness",
    "citation_coverage",
)
