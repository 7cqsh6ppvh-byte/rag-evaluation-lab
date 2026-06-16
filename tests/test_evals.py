"""Eval-metric tests: golden-output baselines + the registered evaljudge subclasses.

The baseline functions are pinned to exact numeric values so that wrapping them in
``shared_core.evaljudge`` judges can never silently change scores.
"""

import asyncio

import pytest
from shared_core.evaljudge import get_judge, list_judges

from rag_lab.evals import (
    AnswerGroundednessJudge,
    CitationCoverageJudge,
    RetrievalHitRateJudge,
    calculate_answer_groundedness,
    calculate_citation_coverage,
    calculate_retrieval_hit_rate,
)


def _run(coro):
    return asyncio.run(coro)


# --------------------------------------------------------------------------- #
# Golden baselines — exact values, the regression anchors.                     #
# --------------------------------------------------------------------------- #


class TestRetrievalHitRate:
    def test_perfect_hit(self):
        retrieved = [{"content": "Python is a programming language."}]
        assert calculate_retrieval_hit_rate(retrieved, ["programming language"]) == 1.0

    def test_miss(self):
        retrieved = [{"content": "Java is a language."}]
        assert calculate_retrieval_hit_rate(retrieved, ["Python"]) == 0.0

    def test_partial_hit(self):
        retrieved = [
            {"content": "Python is a language."},
            {"content": "Ruby is also."},
        ]
        assert calculate_retrieval_hit_rate(retrieved, ["Python", "Go"]) == 0.5

    def test_empty_gold(self):
        assert calculate_retrieval_hit_rate([{"content": "Anything"}], []) == 1.0

    def test_case_insensitive(self):
        retrieved = [{"content": "PYTHON programming"}]
        assert calculate_retrieval_hit_rate(retrieved, ["python"]) == 1.0


class TestAnswerGroundedness:
    def test_fully_grounded(self):
        retrieved = [{"content": "Python is a programming language."}]
        assert (
            calculate_answer_groundedness("Python is a programming language", retrieved)
            == 1.0
        )

    def test_partially_grounded(self):
        retrieved = [{"content": "Python is a language."}]
        score = calculate_answer_groundedness(
            "Python is a wonderful language indeed", retrieved
        )
        assert 0 < score < 1.0

    def test_empty_answer(self):
        assert calculate_answer_groundedness("", [{"content": "x."}]) == 1.0

    def test_golden_exact_value(self):
        # Pin an exact intermediate value so the math can't drift.
        retrieved = [{"content": "alpha beta gamma"}]
        # words: "alpha"(in pool) "zzzzz"(not, len>=4) -> 1/2 = 0.5
        assert calculate_answer_groundedness("alpha zzzzz", retrieved) == 0.5


class TestCitationCoverage:
    def test_no_retrieved(self):
        assert calculate_citation_coverage(["x"], []) == 0.0

    def test_no_citations(self):
        assert calculate_citation_coverage([], [{"content": "x"}]) == 0.0

    def test_full_coverage(self):
        retrieved = [{"content": "Python is a programming language."}]
        assert calculate_citation_coverage(["Python is a"], retrieved) == 1.0

    def test_partial_coverage(self):
        retrieved = [{"content": "Python is a language."}]
        score = calculate_citation_coverage(["Python is", "Rust ownership"], retrieved)
        assert score == 0.5


# --------------------------------------------------------------------------- #
# Judges — registered, and produce the same numbers via JudgeResult.           #
# --------------------------------------------------------------------------- #


class TestJudgesRegistered:
    def test_all_registered(self):
        names = list_judges()
        for name in (
            "retrieval_hit_rate",
            "answer_groundedness",
            "citation_coverage",
        ):
            assert name in names

    def test_get_judge_returns_instances(self):
        assert isinstance(get_judge("retrieval_hit_rate"), RetrievalHitRateJudge)
        assert isinstance(get_judge("answer_groundedness"), AnswerGroundednessJudge)
        assert isinstance(get_judge("citation_coverage"), CitationCoverageJudge)


class TestRetrievalHitRateJudge:
    def test_matches_baseline_value(self):
        retrieved = [{"content": "Python is a language."}, {"content": "Ruby."}]
        gold = ["Python", "Go"]
        baseline = calculate_retrieval_hit_rate(retrieved, gold)
        result = _run(
            get_judge("retrieval_hit_rate").evaluate(
                expected=None,
                actual="",
                context={"retrieved": retrieved, "gold_contexts": gold},
            )
        )
        assert result.score == baseline == 0.5
        assert result.judge == "retrieval_hit_rate"

    def test_threshold_pass(self):
        result = _run(
            RetrievalHitRateJudge(threshold=0.4).evaluate(
                expected=None,
                actual="",
                context={
                    "retrieved": [{"content": "Python here"}],
                    "gold_contexts": ["Python"],
                },
            )
        )
        assert result.passed is True


class TestAnswerGroundednessJudge:
    def test_matches_baseline_value(self):
        retrieved = [{"content": "alpha beta gamma"}]
        answer = "alpha zzzzz"
        baseline = calculate_answer_groundedness(answer, retrieved)
        result = _run(
            get_judge("answer_groundedness").evaluate(
                expected=None, actual=answer, context={"retrieved": retrieved}
            )
        )
        assert result.score == baseline == 0.5

    def test_threshold_fail(self):
        result = _run(
            AnswerGroundednessJudge(threshold=0.9).evaluate(
                expected=None,
                actual="alpha zzzzz",
                context={"retrieved": [{"content": "alpha"}]},
            )
        )
        assert result.passed is False


class TestCitationCoverageJudge:
    def test_full_coverage_passes(self):
        retrieved = [{"content": "Python is a programming language."}]
        result = _run(
            get_judge("citation_coverage").evaluate(
                expected=None,
                actual="",
                context={"citations": ["Python is a"], "retrieved": retrieved},
            )
        )
        assert result.score == 1.0
        assert result.passed is True

    def test_no_citations_fails(self):
        result = _run(
            CitationCoverageJudge().evaluate(
                expected=None,
                actual="",
                context={"citations": [], "retrieved": [{"content": "x"}]},
            )
        )
        assert result.passed is False
        assert result.score == 0.0


@pytest.mark.parametrize(
    "name", ["retrieval_hit_rate", "answer_groundedness", "citation_coverage"]
)
def test_judges_return_bounded_scores(name):
    result = _run(
        get_judge(name).evaluate(
            expected=None,
            actual="some answer",
            context={
                "retrieved": [{"content": "some answer text"}],
                "gold_contexts": ["some"],
                "citations": ["some answer"],
            },
        )
    )
    assert 0.0 <= result.score <= 1.0
