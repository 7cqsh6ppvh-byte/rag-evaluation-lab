"""Markdown / dict reporting for evaluation runs.

``EvaluationReporter.generate_report`` keeps its original per-question markdown table
(unchanged behavior for existing tests). ``generate_run_report`` renders a richer
report for an :class:`rag_lab.runner.EvalRun` including aggregate metrics and the
latency/cost telemetry surfaced by ``shared_core.llmmetrics``.
"""

from __future__ import annotations

from typing import Any, Dict, List


class EvaluationReporter:
    """Exports structured metrics evaluation data as markdown reports."""

    def generate_report(self, run_results: List[Dict]) -> str:
        """Original per-question markdown table (behavior preserved)."""
        report = "# RAG Evaluation Run Report\n\n"
        report += "| Query | Hit Rate | Groundedness | Citations |\n"
        report += "|---|---|---|---|\n"
        for res in run_results:
            report += (
                f"| {res['query']} | {res['hit_rate']:.2f} | "
                f"{res['groundedness']:.2f} | "
                f"{len(res['citations'])} |\n"
            )
        return report

    def generate_run_report(self, run: Dict[str, Any]) -> str:
        """Render a full ``EvalRun`` dict as a markdown report with metrics + cost."""
        metrics = run.get("metrics", {})
        telemetry = run.get("telemetry", {})
        lines = [
            f"# RAG Evaluation Run: {run.get('strategy', 'default')}",
            "",
            "## Aggregate Metrics",
            "",
            f"- Questions: {metrics.get('questions', 0)}",
            f"- Avg hit rate: {metrics.get('avg_hit_rate', 0.0):.3f}",
            f"- Avg groundedness: {metrics.get('avg_groundedness', 0.0):.3f}",
            f"- Avg citation coverage: {metrics.get('avg_citation_coverage', 0.0):.3f}",
            "",
            "## Cost & Latency",
            "",
            f"- Total requests: {telemetry.get('total_requests', 0)}",
            f"- Estimated cost (USD): {telemetry.get('estimated_cost', 0.0):.6f}",
            f"- Avg latency (ms): {telemetry.get('average_latency_ms', 0.0):.2f}",
            f"- p95 latency (ms): {telemetry.get('p95_latency_ms', 0.0):.2f}",
            "",
            "## Per-Question Results",
            "",
            "| Query | Hit Rate | Groundedness | Citation Coverage |",
            "|---|---|---|---|",
        ]
        for res in run.get("results", []):
            lines.append(
                f"| {res['query']} | {res['hit_rate']:.2f} | "
                f"{res['groundedness']:.2f} | {res['citation_coverage']:.2f} |"
            )
        return "\n".join(lines) + "\n"
