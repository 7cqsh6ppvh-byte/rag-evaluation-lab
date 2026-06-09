import math
from typing import Dict, List


class MockVectorSearchEngine:
    """Keyword + embedding-based retrieval engine."""

    def __init__(self, corpus: List[Dict]):
        self.corpus = corpus

    def query(self, text: str, k: int = 2) -> List[Dict]:
        text_lower = text.lower()
        scored = []
        for doc in self.corpus:
            content_lower = doc["content"].lower()
            keyword_score = sum(
                0.5 for word in text_lower.split() if word in content_lower
            )
            embedding_score = self._cosine_proxy(text_lower, content_lower)
            total = keyword_score + embedding_score
            if total > 0:
                scored.append({"content": doc["content"], "score": round(total, 3)})
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:k]

    def _cosine_proxy(self, query: str, doc: str) -> float:
        q_chars = set(query)
        d_chars = set(doc)
        if not q_chars or not d_chars:
            return 0.0
        intersection = q_chars & d_chars
        return len(intersection) / math.sqrt(len(q_chars) * len(d_chars))
