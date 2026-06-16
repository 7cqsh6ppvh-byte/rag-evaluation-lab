"""Command-line entrypoint: run the golden evaluation and the CI regression gate.

Usage::

    rag-eval-gate                 # run goldens over the sample corpus, gate vs baseline
    rag-eval-gate --update-baseline   # run and overwrite the saved baseline
    rag-eval-gate --threshold 0.1     # custom regression threshold

Exits non-zero when a tracked metric drops below the saved baseline by more than the
threshold, so it drops straight into a CI pipeline as a quality gate.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, Sequence

from .gate import check_regression, load_baseline, save_baseline
from .reports import EvaluationReporter
from .runner import (
    GoldenRunner,
    RetrievalConfig,
    load_golden_questions,
    load_sample_corpus,
)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="RAG evaluation + CI regression gate")
    parser.add_argument(
        "--strategy",
        default="semantic",
        choices=["semantic", "fixed", "structural"],
        help="Chunking strategy to evaluate (default: semantic).",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.05,
        help="Max allowed per-metric drop vs baseline before failing (default: 0.05).",
    )
    parser.add_argument(
        "--update-baseline",
        action="store_true",
        help="Overwrite the saved baseline with this run's metrics, then exit 0.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the gate result as JSON instead of human-readable text.",
    )
    args = parser.parse_args(argv)

    from shared_core.docparse import ChunkStrategy

    questions = load_golden_questions()
    corpus = load_sample_corpus()
    run = GoldenRunner().run(
        questions,
        config=RetrievalConfig(
            name=args.strategy, chunk_strategy=ChunkStrategy(args.strategy)
        ),
        documents=corpus,
    )

    if args.update_baseline:
        path = save_baseline(run.metrics)
        print(f"Baseline updated: {path}")
        print(json.dumps(run.metrics, indent=2))
        return 0

    baseline = load_baseline()
    gate = check_regression(run.metrics, baseline, threshold=args.threshold)

    if args.json:
        print(json.dumps({"metrics": run.metrics, "gate": gate.to_dict()}, indent=2))
    else:
        print(EvaluationReporter().generate_run_report(run.to_dict()))
        print(f"Regression gate: {'PASS' if gate.passed else 'FAIL'}")
        for reg in gate.regressions:
            print(
                f"  REGRESSION {reg.metric}: {reg.baseline:.3f} -> "
                f"{reg.current:.3f} (delta {reg.delta:+.3f})"
            )

    return gate.exit_code


if __name__ == "__main__":
    sys.exit(main())
