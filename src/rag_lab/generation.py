from typing import Dict, List


class RAGAnswerGenerator:
    """Simulates query answers incorporating retrieved document references."""
    def generate_answer(self, query: str, retrieved_contexts: List[Dict]) -> Dict:
        if not retrieved_contexts:
            return {"answer": "I do not have sufficient information.", "citations": []}

        combined_context = " ".join([c["content"] for c in retrieved_contexts])
        answer = f"Based on retrieved sources: {combined_context[:80]}..."
        return {
            "answer": answer,
            "citations": [c["content"][:30] for c in retrieved_contexts]
        }
