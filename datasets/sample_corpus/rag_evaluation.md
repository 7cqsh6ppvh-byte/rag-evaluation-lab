# RAG Evaluation

RAG systems are evaluated on retrieval quality, answer groundedness, and citation accuracy.

## What is RAG

Retrieval-Augmented Generation (RAG) is a technique that enhances LLM outputs by retrieving relevant documents before generating responses. By grounding generation in retrieved context, RAG reduces hallucination and lets the model answer questions about private or up-to-date data.

## Retrieval Metrics

RAG systems are evaluated on retrieval quality (hit rate, MRR), answer groundedness, citation accuracy, faithfulness, and relevance.

- **Hit Rate**: Percentage of queries where the correct context appears in retrieved results
- **MRR (Mean Reciprocal Rank)**: Average of 1/rank for the first correct result
- **NDCG**: Normalized Discounted Cumulative Gain — weights position

## Answer Quality

- **Groundedness**: Whether the answer is supported by retrieved context
- **Faithfulness**: Whether the answer is factually consistent with sources
- **Citation Accuracy**: Whether citations point to the correct source passages

A citation in RAG is a reference to the source document or chunk that supports an LLM's generated answer, enabling users to verify factual claims.

## Chunking

Chunking strategies include fixed-size sliding windows, sentence-based splitting, paragraph-based splitting, and recursive character splitting. The choice of chunking strategy significantly impacts retrieval quality.

## Hallucination

Hallucination occurs when an LLM generates factually incorrect or unsupported information not present in its training data or retrieval context. RAG systems reduce hallucination by grounding responses in retrieved documents.

See also: vector_search, langchain_intro.
