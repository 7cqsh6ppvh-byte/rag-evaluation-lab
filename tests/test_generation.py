from rag_lab.generation import RAGAnswerGenerator


class TestRAGAnswerGenerator:
    def test_generates_answer_with_context(self):
        gen = RAGAnswerGenerator()
        result = gen.generate_answer(
            "What is Python?",
            [{"content": "Python is a programming language.", "score": 0.5}],
        )
        assert "answer" in result
        assert "citations" in result
        assert "Python" in result["answer"]

    def test_empty_context_returns_no_info(self):
        gen = RAGAnswerGenerator()
        result = gen.generate_answer("query", [])
        assert "sufficient information" in result["answer"]
        assert result["citations"] == []

    def test_citations_match_context(self):
        gen = RAGAnswerGenerator()
        contexts = [
            {"content": "Context chunk A here.", "score": 0.8},
            {"content": "Context chunk B here.", "score": 0.6},
        ]
        result = gen.generate_answer("query", contexts)
        assert len(result["citations"]) == 2

    def test_answer_truncates_long_context(self):
        gen = RAGAnswerGenerator()
        long_content = "x" * 200
        result = gen.generate_answer(
            "query", [{"content": long_content, "score": 0.5}]
        )
        assert len(result["answer"]) < len(long_content) + 50
