"""CI regression gate for RAG eval metrics.

Compares a freshly computed metrics dict against a saved JSON baseline and fails
(non-zero exit) when any tracked metric drops by more than ``threshold`` below its
baseline value. This is the mechanism that lets a RAG pipeline change be blocked in
CI when it regresses retrieval quality, mirroring
``shared_core.evaljudge.DriftDetector`` but at the aggregate-metric level so it can be
wired straight into a pipeline (``exit code 1``).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_BASELINE = (
    Path(__file__).resolve().parents[2] / "datasets" / "baseline_metrics.json"
)
TRACKED_METRICS = ("avg_hit_rate", "avg_groundedness", "avg_citation_coverage")


@dataclass
class MetricRegression:
    """A single metric that dropped below its baseline by more than the threshold."""

    metric: str
    baseline: float
    current: float
    delta: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "metric": self.metric,
            "baseline": self.baseline,
            "current": self.current,
            "delta": self.delta,
        }


@dataclass
class GateResult:
    """Outcome of a regression-gate check."""

    passed: bool
    threshold: float
    regressions: List[MetricRegression] = field(default_factory=list)
    comparisons: Dict[str, Dict[str, float]] = field(default_factory=dict)

    @property
    def exit_code(self) -> int:
        return 0 if self.passed else 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "threshold": self.threshold,
            "regressions": [r.to_dict() for r in self.regressions],
            "comparisons": self.comparisons,
            "exit_code": self.exit_code,
        }


def load_baseline(path: Optional[Path] = None) -> Dict[str, float]:
    """Load the saved baseline metrics, or ``{}`` if none exists yet."""
    path = Path(path or DEFAULT_BASELINE)
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("metrics", data)


def save_baseline(metrics: Dict[str, Any], path: Optional[Path] = None) -> Path:
    """Persist ``metrics`` as the regression baseline."""
    path = Path(path or DEFAULT_BASELINE)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "metrics": {k: metrics[k] for k in TRACKED_METRICS if k in metrics},
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def check_regression(
    current: Dict[str, float],
    baseline: Optional[Dict[str, float]] = None,
    *,
    threshold: float = 0.05,
    baseline_path: Optional[Path] = None,
) -> GateResult:
    """Compare ``current`` metrics to ``baseline``; flag drops beyond ``threshold``.

    A missing baseline (first run) passes trivially. Each tracked metric present in
    both is compared; a regression is when ``current < baseline - threshold``.
    """
    baseline = baseline if baseline is not None else load_baseline(baseline_path)
    regressions: List[MetricRegression] = []
    comparisons: Dict[str, Dict[str, float]] = {}
    for metric in TRACKED_METRICS:
        if metric not in baseline or metric not in current:
            continue
        base_val = float(baseline[metric])
        cur_val = float(current[metric])
        delta = round(cur_val - base_val, 6)
        comparisons[metric] = {
            "baseline": base_val,
            "current": cur_val,
            "delta": delta,
        }
        if cur_val < base_val - threshold:
            regressions.append(
                MetricRegression(
                    metric=metric,
                    baseline=base_val,
                    current=cur_val,
                    delta=delta,
                )
            )
    return GateResult(
        passed=not regressions,
        threshold=threshold,
        regressions=regressions,
        comparisons=comparisons,
    )
