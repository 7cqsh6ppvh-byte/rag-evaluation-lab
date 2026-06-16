"""CI regression-gate tests."""

import json

from rag_lab.gate import (
    check_regression,
    load_baseline,
    save_baseline,
)


class TestCheckRegression:
    def test_no_baseline_passes(self):
        result = check_regression({"avg_hit_rate": 0.4}, {})
        assert result.passed is True
        assert result.exit_code == 0

    def test_improvement_passes(self):
        baseline = {"avg_hit_rate": 0.4, "avg_groundedness": 0.8}
        current = {"avg_hit_rate": 0.5, "avg_groundedness": 0.85}
        result = check_regression(current, baseline)
        assert result.passed is True
        assert result.regressions == []

    def test_small_drop_within_threshold_passes(self):
        baseline = {"avg_hit_rate": 0.40}
        current = {"avg_hit_rate": 0.37}  # drop 0.03 < 0.05
        assert check_regression(current, baseline, threshold=0.05).passed is True

    def test_large_drop_fails(self):
        baseline = {"avg_hit_rate": 0.40}
        current = {"avg_hit_rate": 0.30}  # drop 0.10 > 0.05
        result = check_regression(current, baseline, threshold=0.05)
        assert result.passed is False
        assert result.exit_code == 1
        assert result.regressions[0].metric == "avg_hit_rate"
        assert result.regressions[0].delta == -0.1

    def test_multiple_regressions_reported(self):
        baseline = {"avg_hit_rate": 0.5, "avg_groundedness": 0.9}
        current = {"avg_hit_rate": 0.2, "avg_groundedness": 0.5}
        result = check_regression(current, baseline, threshold=0.05)
        assert len(result.regressions) == 2

    def test_comparisons_populated(self):
        result = check_regression(
            {"avg_hit_rate": 0.45}, {"avg_hit_rate": 0.40}, threshold=0.05
        )
        assert result.comparisons["avg_hit_rate"]["delta"] == 0.05

    def test_serialization(self):
        result = check_regression(
            {"avg_hit_rate": 0.30}, {"avg_hit_rate": 0.40}, threshold=0.05
        )
        d = result.to_dict()
        assert d["passed"] is False
        assert d["exit_code"] == 1


class TestBaselinePersistence:
    def test_save_and_load_roundtrip(self, tmp_path):
        path = tmp_path / "baseline.json"
        metrics = {
            "avg_hit_rate": 0.4,
            "avg_groundedness": 0.8,
            "avg_citation_coverage": 1.0,
            "questions": 10,
        }
        save_baseline(metrics, path)
        loaded = load_baseline(path)
        assert loaded["avg_hit_rate"] == 0.4
        # "questions" is not a tracked metric and is dropped from the baseline.
        assert "questions" not in loaded

    def test_load_missing_returns_empty(self, tmp_path):
        assert load_baseline(tmp_path / "nope.json") == {}

    def test_saved_file_is_valid_json(self, tmp_path):
        path = tmp_path / "b.json"
        save_baseline({"avg_hit_rate": 0.5}, path)
        data = json.loads(path.read_text())
        assert data["metrics"]["avg_hit_rate"] == 0.5

    def test_bundled_baseline_exists_and_passes(self, goldens, corpus):
        from rag_lab.runner import GoldenRunner, RetrievalConfig

        baseline = load_baseline()
        assert baseline  # the repo ships a baseline
        run = GoldenRunner().run(
            goldens, config=RetrievalConfig(name="semantic"), documents=corpus
        )
        assert check_regression(run.metrics, baseline).passed is True
