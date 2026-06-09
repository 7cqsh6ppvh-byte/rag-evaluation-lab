from typing import Dict, List


class EvaluationReporter:
    """Exports structured metrics evaluation data as markdown reports."""

    def generate_report(self, run_results: List[Dict]) -> str:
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
