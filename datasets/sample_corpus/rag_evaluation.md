[[vector_search]]

# RAG Evaluation

RAG systems are evaluated on retrieval quality, answer groundedness, and citation accuracy.

## Retrieval Metrics

- **Hit Rate**: Percentage of queries where the correct context appears in retrieved results
- **MRR (Mean Reciprocal Rank)**: Average of 1/rank for the first correct result
- **NDCG**: Normalized Discounted Cumulative Gain — weights position

## Answer Quality

- **Groundedness**: Whether the answer is supported by retrieved context
- **Faithfulness**: Whether the answer is factually consistent with sources
- **Citation Accuracy**: Whether citations point to the correct source passages

## Chunking

Chunking strategies include fixed-size sliding windows, sentence-based splitting, paragraph-based splitting, and recursive character splitting. The choice of chunking strategy significantly impacts retrieval quality.

## Hallucination

Hallucination occurs when an LLM generates factually incorrect or unsupported information not present in its training data or retrieval context. RAG systems reduce hallucination by grounding responses in retrieved documents.

See also: [[langchain_intro]]
