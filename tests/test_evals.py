from rag_lab.evals import (
    calculate_answer_groundedness,
    calculate_retrieval_hit_rate,
)


class TestRetrievalHitRate:
    def test_perfect_hit(self):
        retrieved = [{"content": "Python is a programming language."}]
        gold = ["programming language"]
        score = calculate_retrieval_hit_rate(retrieved, gold)
        assert score == 1.0

    def test_miss(self):
        retrieved = [{"content": "Java is a language."}]
        gold = ["Python"]
        score = calculate_retrieval_hit_rate(retrieved, gold)
        assert score == 0.0

    def test_partial_hit(self):
        retrieved = [
            {"content": "Python is a language."},
            {"content": "Ruby is also."},
        ]
        gold = ["Python", "Go"]
        score = calculate_retrieval_hit_rate(retrieved, gold)
        assert score == 0.5

    def test_empty_gold(self):
        retrieved = [{"content": "Anything"}]
        score = calculate_retrieval_hit_rate(retrieved, [])
        assert score == 1.0

    def test_case_insensitive(self):
        retrieved = [{"content": "PYTHON programming"}]
        gold = ["python"]
        score = calculate_retrieval_hit_rate(retrieved, gold)
        assert score == 1.0


class TestAnswerGroundedness:
    def test_fully_grounded(self):
        retrieved = [{"content": "Python is a programming language."}]
        answer = "Python is a programming language"
        score = calculate_answer_groundedness(answer, retrieved)
        assert score == 1.0

    def test_partially_grounded(self):
        retrieved = [{"content": "Python is a language."}]
        answer = "Python is a wonderful language indeed"
        score = calculate_answer_groundedness(answer, retrieved)
        assert 0 < score < 1.0

    def test_ungrounded(self):
        retrieved = [{"content": "Java is a language."}]
        answer = "Python programming"
        score = calculate_answer_groundedness(answer, retrieved)
        assert 0 <= score < 1.0

    def test_short_words_always_grounded(self):
        retrieved = [{"content": "The cat sat."}]
        answer = "The cat sat on the mat"
        score = calculate_answer_groundedness(answer, retrieved)
        assert score > 0.5

    def test_empty_answer(self):
        retrieved = [{"content": "Some text."}]
        score = calculate_answer_groundedness("", retrieved)
        assert score == 1.0
