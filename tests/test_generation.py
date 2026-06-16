"""Answer-generation tests: offline extractive answer + the LLM/telemetry path."""

from rag_lab.generation import RAGAnswerGenerator


class TestRAGAnswerGenerator:
    def test_generates_answer_with_context(self):
        gen = RAGAnswerGenerator()
        result = gen.generate_answer(
            "What is Python?",
            [{"content": "Python is a programming language.", "score": 0.5}],
        )
        assert "answer" in result
        assert "Python" in result["answer"]
        assert result["citations"]

    def test_empty_context_returns_no_info(self):
        result = RAGAnswerGenerator().generate_answer("query", [])
        assert "sufficient information" in result["answer"]
        assert result["citations"] == []

    def test_citations_match_context(self):
        contexts = [
            {"content": "Context chunk A here.", "score": 0.8},
            {"content": "Context chunk B here.", "score": 0.6},
        ]
        result = RAGAnswerGenerator().generate_answer("query", contexts)
        assert len(result["citations"]) == 2


class TestLLMPath:
    def test_mocked_response_short_circuits(self):
        gen = RAGAnswerGenerator()
        out = gen.generate_answer_llm(
            "q",
            [{"content": "some context", "score": 0.5}],
            mocked_response="A grounded answer.",
        )
        assert out["answer"] == "A grounded answer."
        assert out["telemetry"]["error"] is None

    def test_records_telemetry(self):
        gen = RAGAnswerGenerator()
        gen.generate_answer_llm(
            "q",
            [{"content": "ctx", "score": 0.5}],
            mocked_response="answer",
            model="gpt-4o-mini",
            prompt_version="v1",
        )
        summary = gen.metrics.summary()
        assert summary["total_requests"] == 1
        assert summary["estimated_cost"] >= 0.0
        assert "v1" in summary["cost_by_prompt_version"]

    def test_no_key_falls_back_to_offline(self):
        # No mocked_response and no API keys -> graceful offline fallback.
        gen = RAGAnswerGenerator(api_keys={})
        out = gen.generate_answer_llm(
            "q", [{"content": "fallback context here", "score": 0.5}]
        )
        assert "fallback context" in out["answer"]
        assert out["telemetry"]["error"] is None

    def test_empty_context_llm_path(self):
        gen = RAGAnswerGenerator()
        out = gen.generate_answer_llm("q", [], mocked_response="ignored")
        assert "sufficient information" in out["answer"]
        assert out["telemetry"]["model"]
