# Failure Modes & Mitigation - RAG Evaluation Lab

This document details anticipated failure modes, detection strategies, and mitigation pathways for the RAG Evaluation Lab.

---

## 1. LLM-as-a-Judge Evaluation Biases & Hallucinations

- **Cause**: Groundedness and citation presence are scored using an LLM evaluator. The evaluator model itself can hallucinate, exhibit length bias (preferring longer answers), or positional bias (preferring information at the beginning/end).
- **Impact**: Inaccurate evaluation scores, leading to wrong conclusions about chunking or retrieval strategies.
- **Detection**:
  - Reviewing a sample of evaluation runs manually.
  - Tracking discrepancy scores between different evaluator models (e.g., comparing Claude vs GPT-4 scores).
- **Mitigation**: Use strict, few-shot prompting templates for the evaluator. Enforce binary or structured JSON outputs rather than free-form text.
- **Future Fix**: Implement consensus scoring (using multiple independent judge models) and validate the evaluator prompt against a small, manually labeled golden baseline.

---

## 2. API Rate Limits & Cost Spikes

- **Cause**: Running bulk evaluations over hundreds of questions fires numerous concurrent queries to external LLM providers for both generation and judging.
- **Impact**: Bulk runs fail halfway with 429 Rate Limit errors, causing partial datasets. Wasted token costs on incomplete runs.
- **Detection**:
  - API responses return HTTP 429.
  - Evaluation execution terminates with a traceback.
- **Mitigation**: Implement rate-limiting queues, retry mechanisms, and exponential backoff in the evaluation runner.
- **Future Fix**: Queue evaluation tasks using Celery and Redis to throttle concurrency. Implement local model evaluation (e.g., using Llama-3-8B via Ollama/vLLM) to make bulk judging cost-free.

---

## 3. Evaluation Dataset Contamination

- **Cause**: The evaluation "golden questions" or their corresponding target answers are accidentally added to the vector index corpus.
- **Impact**: Retrieval hit-rates and answer scores will be artificially close to 100%, hiding actual retrieval degradation in production.
- **Detection**:
  - Hit-rate scores are 1.0 (perfect) across all chunking strategies.
  - Retrieved documents exactly match the question prompts.
- **Mitigation**: Maintain distinct databases/namespaces for evaluation inputs and indexing targets.
- **Future Fix**: Implement a validation check that queries the vector index with the evaluation corpus prior to indexing to ensure zero similarity match.

---

## 4. Vector Query / Recall Failures

- **Cause**: Misconfigured pgvector distance operators (e.g., using L2 distance `<->` instead of cosine distance `<=>` on normalized vectors, or mismatching dimension sizes).
- **Impact**: Completely irrelevant chunks are retrieved, leading to 0% hit-rate and high hallucination flags.
- **Detection**:
  - Evaluation reports display extremely low retrieval_hit_rate.
  - Retrieval query execution raises dimensional mismatch errors in logs.
- **Mitigation**: Validate the database schema matches the embedding model dimensions (e.g., 1536 for `text-embedding-ada-002`). Ensure correct SQLAlchemy query binding.
- **Future Fix**: Add pre-run diagnostic tests verifying vector query recall on a 1-item corpus.
