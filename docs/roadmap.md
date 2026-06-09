# Project Roadmap - RAG Evaluation Lab

This document outlines the milestones and roadmap of the RAG Evaluation Lab.

---

## Milestone 1: Metrics & Evaluation Harness (Completed)
- **Vector Storage Core**: Ingestion and indexing pipeline backing pgvector distance queries.
- **Metric Definitions**: Structured hit-rate scoring, citation coverage metrics, and groundedness checks.
- **Evaluation Runner**: Executing query evaluation runs over a structured "golden question" dataset.
- **Resource Profiling**: Track generation latency and cost per answer.

---

## Milestone 2: Strategy Comparisons & CI Gates (Planned)
- **Side-by-Side Comparator**: A visualization tool allowing users to compare different chunk sizes (e.g., 256 vs 512 tokens) and distance metrics (e.g., cosine vs L2).
- **Markdown / HTML Report Exporter**: Automatically generate comprehensive reports detailing performance differentials, cost per token, and hallucination rates.
- **CI Build Gates**: Integrate evaluation checks directly into GitHub Actions, failing PR builds if evaluation scores drop below baseline criteria.
- **Interactive Evaluation Playground**: Web dashboard where developers can query the RAG system and inspect chunk origins and evaluator scores in real-time.

---

## Milestone 3: Advanced Retrieval & Bootstrapping (Future)
- **Hybrid Retrieval (RRF)**: Implement hybrid search combining SQL BM25 (full-text index) and pgvector semantic search using Reciprocal Rank Fusion.
- **Synthetic Golden Dataset Bootstrapping**: Generate query-answer pairs automatically from raw ingested directories using LLM-bootstrapping pipelines.
- **Dynamic Feedback Loop**: Automatically ingest failed production user queries (identified via LLM monitor) directly into the evaluation dataset.
