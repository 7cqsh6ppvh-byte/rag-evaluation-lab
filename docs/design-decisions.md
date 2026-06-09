# Design Decisions

This document registers the key architectural choices made during the development of RAG Evaluation Lab. Each decision follows ADR (Architecture Decision Record) format.

## Decision 1: Use of Shared Core Utilities

- **Context**: Every project in the showcase portfolio needs boilerplate code for database connections, logging configuration, error handling, and schema validation. Duplicating this across 12 repositories creates drift and multiplies bug surface area.
- **Options**:
  1. Duplicate the utilities inside each repository.
  2. Implement a local package `shared-core` that projects depend on via `pip install -e ../shared-core`.
- **Choice**: Option 2.
- **Tradeoff**: Increases alignment across repos and ensures a single bug-fix location. However, requires installing `shared-core` locally before working on any child repository, and the relative-path install breaks in isolated CI environments (GitHub Actions). For RAG Evaluation Lab specifically, shared-core provides `DatabaseManager` (for pgvector connections), `RedisManager` (for Celery broker), `setup_logging` (for structured eval run logging), and `BaseAppConfig` (which `AppConfig` extends).

## Decision 2: Docker Compose for Local Isolation

- **Context**: RAG Evaluation Lab requires PostgreSQL with the pgvector extension for vector storage and Redis for the Celery task broker. Developers need these running locally during development and evaluation runs.
- **Options**:
  1. Rely on host-installed Postgres and Redis.
  2. Configure `docker-compose.yml` for isolated container setups.
- **Choice**: Option 2, using `pgvector/pgvector:pg16` and `redis:7-alpine`.
- **Tradeoff**: High reproducibility, zero dependency pollution on host machine. Takes slightly more disk space for Docker volumes. The pgvector extension is pre-installed in the image — no manual `CREATE EXTENSION vector` needed in most cases.

## Decision 3: Golden Question Datasets for Evaluation

- **Context**: RAG systems are notoriously hard to evaluate without ground truth. You can measure latency and cost mechanically, but retrieval quality and answer correctness require knowing what the *right* answer should be. The alternative — LLM-as-judge — is expensive, non-deterministic, and introduces circular dependency (using an LLM to evaluate an LLM).
- **Options**:
  1. Use LLM-as-judge for all quality metrics (RAGAS-style).
  2. Define golden question datasets with known-correct contexts and expected answers, score retrieval and generation against them deterministically.
  3. Hybrid: golden datasets for retrieval metrics, LLM-as-judge for generation quality.
- **Choice**: Option 2 for MVP, with Option 3 as a future enhancement. The current `run_demo.py` defines a `golden_set` with `query` and `gold_contexts` fields, and `calculate_retrieval_hit_rate()` checks whether gold contexts appear in retrieved results using string containment.
- **Tradeoff**: Golden datasets require upfront curation effort and only evaluate what you've explicitly defined. However, they produce deterministic, reproducible scores — critical for CI regression gates and strategy comparisons. LLM-as-judge can be added later for nuanced generation quality without replacing the golden dataset approach for retrieval metrics.

## Decision 4: pgvector Over Dedicated Vector Databases

- **Context**: Embedding storage requires a vector similarity search engine. Dedicated solutions like Pinecone, Weaviate, Milvus, or Qdrant offer optimized indexing and managed hosting. PostgreSQL with pgvector adds vector capabilities to a standard relational database.
- **Options**:
  1. Pinecone (managed, cloud-only).
  2. Weaviate or Qdrant (self-hosted, dedicated vector DB).
  3. PostgreSQL + pgvector (vector search as a Postgres extension).
- **Choice**: Option 3. The `docker-compose.yml` uses `pgvector/pgvector:pg16`.
- **Tradeoff**: pgvector is not the fastest option for billion-scale datasets, but RAG Evaluation Lab operates on curated evaluation corpora (hundreds to thousands of documents, not millions). The key advantage: relational metadata (eval run results, golden questions, chunk strategies) lives in the same database as the vectors. No cross-database joins or dual-write consistency problems. pgvector's `ivfflat` and `hnsw` indexes are sufficient for evaluation-scale workloads. Also: one fewer Docker service to manage.

## Decision 5: Multiple Chunking Strategies as First-Class Comparisons

- **Context**: Chunk size and overlap are the single largest lever on RAG retrieval quality, yet most tutorials hardcode a single strategy. The evaluation lab needs to answer questions like "does 500-token chunks with 50-token overlap outperform 1000-token chunks with no overlap for this corpus?"
- **Options**:
  1. Pick one "good enough" chunking strategy and hardcode it.
  2. Implement a `ChunkingStrategy` interface and allow multiple implementations, storing chunks tagged with their strategy name in the database.
- **Choice**: Option 2. The planned schema tags each chunk with a `strategy` field (e.g., `'fixed_500'`, `'sentence'`, `'recursive_1000'`), enabling side-by-side eval runs that differ only in chunking strategy.
- **Tradeoff**: More complex ingestion (same document stored multiple times with different chunk boundaries), higher storage costs, and evaluation runs must be parameterized by strategy. But this is exactly the point of an evaluation lab — the complexity is the value.

## Decision 6: Separate Evaluation Scoring from Generation

- **Context**: In many RAG implementations, evaluation logic is mixed into the generation pipeline — checking retrieval quality inside the same function that generates answers. This makes it impossible to evaluate retrieval independently of generation, or to swap out generation models without rewriting eval code.
- **Options**:
  1. Inline evaluation checks in `RAGAnswerGenerator.generate_answer()`.
  2. Separate `evals.py` module with standalone scoring functions that operate on retrieval results and generated answers independently.
- **Choice**: Option 2. `calculate_retrieval_hit_rate(retrieved, gold_references)` and `calculate_answer_groundedness(answer, retrieved)` are pure functions in `evals.py` that accept data and return scores — no dependency on the retrieval engine or generator.
- **Tradeoff**: Requires passing intermediate results (retrieved chunks, generated answer) explicitly through the pipeline instead of evaluating inline. But this separation enables: (a) testing retrieval quality without running generation, (b) comparing generation models against the same retrieval results, (c) adding new metrics without touching generation code, (d) running eval scoring in parallel via Celery tasks.

## Decision 7: Mock Vector Search for Offline Testing

- **Context**: During development, running evaluation cycles requires either a live pgvector database with pre-embedded documents, or a mock. Requiring full infrastructure for every test run slows development and makes CI harder.
- **Options**:
  1. Always require Docker + pgvector running for any evaluation.
  2. Provide `MockVectorSearchEngine` that simulates retrieval with keyword matching, no embeddings needed.
  3. Use SQLite with a vector extension for lightweight local testing.
- **Choice**: Option 2. `MockVectorSearchEngine` takes an in-memory corpus, scores documents by counting word overlaps with the query, and returns ranked top-k results. The demo script (`run_demo.py`) uses this exclusively.
- **Tradeoff**: The mock's keyword-overlap scoring behaves very differently from cosine similarity on real embeddings — tests that pass with the mock may fail with real vectors. This is acceptable because the mock's purpose is to validate the evaluation pipeline (scoring functions, report generation, golden dataset format), not to simulate realistic retrieval quality. When real pgvector search is implemented, the mock should be retained for fast unit tests and CI.
