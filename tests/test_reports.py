"""Reporting tests: per-question markdown table + full run report."""

from rag_lab.reports import EvaluationReporter


class TestEvaluationReporter:
    def test_report_has_title(self):
        report = EvaluationReporter().generate_report([])
        assert "# RAG Evaluation Run Report" in report

    def test_report_has_table_headers(self):
        report = EvaluationReporter().generate_report([])
        assert "Query" in report
        assert "Hit Rate" in report
        assert "Groundedness" in report

    def test_report_includes_results(self):
        results = [
            {
                "query": "What is Python?",
                "hit_rate": 0.8,
                "groundedness": 0.9,
                "citations": ["source1", "source2"],
            }
        ]
        report = EvaluationReporter().generate_report(results)
        assert "What is Python?" in report
        assert "0.80" in report
        assert "0.90" in report
        assert "2" in report

    def test_empty_results(self):
        report = EvaluationReporter().generate_report([])
        lines = [line for line in report.split("\n") if line.startswith("|")]
        assert len(lines) == 2


class TestRunReport:
    def _run(self):
        return {
            "strategy": "semantic",
            "metrics": {
                "questions": 2,
                "avg_hit_rate": 0.5,
                "avg_groundedness": 0.81,
                "avg_citation_coverage": 1.0,
            },
            "telemetry": {
                "total_requests": 2,
                "estimated_cost": 0.0012,
                "average_latency_ms": 5.0,
                "p95_latency_ms": 9.0,
            },
            "results": [
                {
                    "query": "q1",
                    "hit_rate": 1.0,
                    "groundedness": 0.9,
                    "citation_coverage": 1.0,
                },
                {
                    "query": "q2",
                    "hit_rate": 0.0,
                    "groundedness": 0.72,
                    "citation_coverage": 1.0,
                },
            ],
        }

    def test_run_report_has_sections(self):
        report = EvaluationReporter().generate_run_report(self._run())
        assert "RAG Evaluation Run: semantic" in report
        assert "Aggregate Metrics" in report
        assert "Cost & Latency" in report
        assert "Citation Coverage" in report

    def test_run_report_includes_metrics(self):
        report = EvaluationReporter().generate_run_report(self._run())
        assert "0.500" in report  # avg hit rate
        assert "0.001200" in report  # cost

    def test_run_report_lists_questions(self):
        report = EvaluationReporter().generate_run_report(self._run())
        assert "q1" in report and "q2" in report
