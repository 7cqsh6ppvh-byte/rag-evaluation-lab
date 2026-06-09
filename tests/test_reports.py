from rag_lab.reports import EvaluationReporter


class TestEvaluationReporter:
    def test_report_has_title(self):
        reporter = EvaluationReporter()
        report = reporter.generate_report([])
        assert "# RAG Evaluation Run Report" in report

    def test_report_has_table_headers(self):
        reporter = EvaluationReporter()
        report = reporter.generate_report([])
        assert "Query" in report
        assert "Hit Rate" in report
        assert "Groundedness" in report

    def test_report_includes_results(self):
        reporter = EvaluationReporter()
        results = [
            {
                "query": "What is Python?",
                "hit_rate": 0.8,
                "groundedness": 0.9,
                "citations": ["source1", "source2"],
            }
        ]
        report = reporter.generate_report(results)
        assert "What is Python?" in report
        assert "0.80" in report
        assert "0.90" in report
        assert "2" in report

    def test_empty_results(self):
        reporter = EvaluationReporter()
        report = reporter.generate_report([])
        lines = [l for l in report.split("\n") if l.startswith("|")]
        assert len(lines) == 2
