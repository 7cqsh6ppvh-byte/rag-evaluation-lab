from typing import Dict, List


def calculate_retrieval_hit_rate(
    retrieved: List[Dict], gold_references: List[str]
) -> float:
    """Measures if the correct gold context was fetched."""
    if not gold_references:
        return 1.0
    hits = 0
    for gold in gold_references:
        for ret in retrieved:
            if gold.lower() in ret["content"].lower():
                hits += 1
                break
    return hits / len(gold_references)


def calculate_answer_groundedness(answer: str, retrieved: List[Dict]) -> float:
    """Estimates groundedness (hallucination reduction score)."""
    words = answer.lower().split()
    source_pool = " ".join([r["content"].lower() for r in retrieved])
    matched = sum(1 for w in words if w in source_pool or len(w) < 4)
    return matched / len(words) if words else 1.0
