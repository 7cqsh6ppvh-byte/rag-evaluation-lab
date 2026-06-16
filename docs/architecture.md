# Architecture

## System Overview

RAG Evaluation Lab quantifies the quality of Retrieval-Augmented Generation pipelines. It is the *instrumentation* layer, not a production RAG service: ingest a corpus, chunk it, embed it, store vectors, retrieve against golden questions, generate grounded answers, and score retrieval hit rate, answer groundedness, and citation coverage — then compare strategies and gate CI on regressions.

Every stage is a composable module so a configuration (chunk strategy, chunk size, top-k) can be swapped and re-evaluated against the same goldens. The whole system is **offline-first**: the default embedding provider is a deterministic hash fallback (no `torch`/`sentence-transformers`), the default vector store and eval store are in-memory, and the default answerer is deterministic — so tests, the demo, and the CI gate are fully reproducible. Real OpenAI/Anthropic generation and pgvector persistence activate when keys / a database are present, behind the same interfaces.

## Component Map

| Module | File | Responsibility |
|--------|------|----------------|
| **API** | `main.py` | FastAPI app; lifespan DB probe selects the persistence backend; all endpoints |
| **Config** | `config.py` | `AppConfig(BaseAppConfig)` |
| **Errors** | `errors.py` | Re-exports `application_error_handler` |
| **Retrieval** | `retrieval.py` | `VectorSearchEngine` — embeds via `shared_core.embeddings`, stores/searches via `shared_core.vectorstore`; `MockVectorSearchEngine` back-compat alias |
| **Ingestion** | `ingestion.py` | `IngestionPipeline` / `chunk_documents` — chunk → SHA-256 dedup → embed → index |
| **Evaluation** | `evals.py` | Golden baseline functions + registered `Judge` subclasses |
| **Generation** | `generation.py` | `RAGAnswerGenerator` — offline extractive + LLM path; records `shared_core.llmmetrics` |
| **Runner** | `runner.py` | `GoldenRunner`, `RetrievalConfig`, `compare_strategies`, dataset loaders |
| **Gate** | `gate.py` | `check_regression` / `save_baseline` / `load_baseline` |
| **Reporting** | `reports.py` | `EvaluationReporter` |
| **Persistence** | `models.py`, `store.py`, `db.py` | `EvalRunRow`, in-memory + DB stores, availability probe |
| **Worker** | `worker.py` | Celery app + `run_evaluation_task` / importable `run_evaluation_pipeline` |
| **CLI** | `cli.py` | `rag-eval-gate` entrypoint |

## Data Flow

```mermaid
sequenceDiagram
    participant Client
    participant API as FastAPI
    participant Ing as IngestionPipeline
    participant Eng as VectorSearchEngine
    participant Store as VectorStore
    participant Gen as RAGAnswerGenerator
    participant Run as GoldenRunner
    participant Judge as evaljudge Judges
    participant ES as EvalStore

    Note over Client,ES: Ingestion
    Client->>API: POST /ingest {documents}
    API->>Ing: chunk_text → dedup → embed
    Ing->>Store: add_many(vectors)

    Note over Client,ES: Query
    Client->>API: POST /query {query, k}
    API->>Eng: embed(query) → cosine top-k
    Eng->>Store: query(vector, top_k)
    Store-->>Eng: ranked hits
    Eng->>Gen: generate_answer(query, chunks)
    Gen-->>API: answer + citations + telemetry

    Note over Client,ES: Evaluation
    Client->>API: POST /eval/run {queries, config}
    API->>Run: run(goldens, config)
    loop per golden question
        Run->>Eng: retrieve top-k
        Run->>Gen: generate answer
        Run->>Judge: retrieval_hit_rate / answer_groundedness / citation_coverage
    end
    Run-->>API: EvalRun (metrics + llmmetrics cost/latency)
    API->>ES: save_run(payload)
    Client->>API: GET /eval/results/{id}
    API-->>Client: persisted run
```

## Retrieval & Embeddings

`VectorSearchEngine` is the real retrieval core:

- **Embedding** — `shared_core.embeddings.get_embedding_provider(offline=True)` returns `HashFallbackProvider`: a deterministic sha256 → seeded, L2-normalized 384-d vector. With `OPENAI_API_KEY` set (and `offline=False`), it returns `OpenAIEmbeddingProvider` instead — no code change at call sites.
- **Storage / search** — `shared_core.vectorstore.get_vector_store` returns `InMemoryVectorStore` (cosine over a dict) offline, or `PgVectorStore` (pgvector `<=>` operator) when a `DatabaseManager` is supplied. `query` embeds the question and returns top-k by cosine similarity.
- **Chunk identity** — each chunk id is `"{doc_key}::chunk-{i}"` derived from the document's `id`/`source`, so chunks from documents sharing a `source` never collide in the store (a subtle but load-bearing correctness detail — the store keys by id).

## Judges & Golden Baselines

`evals.py` has two layers:

1. **Golden baseline functions** — `calculate_retrieval_hit_rate`, `calculate_answer_groundedness`, `calculate_citation_coverage` preserve exact original numeric behavior. Golden-output tests in `test_evals.py` pin their values.
2. **Judges** — `RetrievalHitRateJudge`, `AnswerGroundednessJudge`, `CitationCoverageJudge` are `shared_core.evaljudge.Judge` subclasses registered in the shared registry. They wrap the baselines and reuse `CitationJudge` for marker presence, producing the *same numbers* through the uniform `JudgeResult` interface. Tests assert judge score == baseline value, so swapping in the shared judges can never silently drift scores.

## Storage Model

`EvalRunRow` (`models.py`) persists one row per run: strategy, aggregate metrics, cost/latency summary, the strategy config (JSON), and the full run payload (JSON). The schema is provisioned by `alembic/versions/0001_initial_eval_runs.py`.

```sql
CREATE TABLE eval_runs (
    id                    VARCHAR(36) PRIMARY KEY,
    strategy              VARCHAR(100) NOT NULL,
    questions             INTEGER NOT NULL,
    avg_hit_rate          FLOAT NOT NULL,
    avg_groundedness      FLOAT NOT NULL,
    avg_citation_coverage FLOAT NOT NULL,
    estimated_cost_usd    FLOAT NOT NULL,
    avg_latency_ms        FLOAT NOT NULL,
    config                JSON NOT NULL,
    payload               JSON NOT NULL,
    created_at            TIMESTAMPTZ NOT NULL,
    updated_at            TIMESTAMPTZ NOT NULL
);
```

`InMemoryEvalStore` and `DatabaseEvalStore` implement the same `save_run` / `list_runs` / `get_run` interface, so the API behaves identically regardless of backend.

## Database Availability Probe

`db.check_db()` lazily builds a `DatabaseManager`, runs `SELECT 1`, and creates tables. On any failure (driver missing, server unreachable) it logs a warning and leaves `db_available = False`, so `build_store()` returns the in-memory store. The probe runs in the FastAPI lifespan and in the Celery worker, giving DB persistence by default with a graceful in-memory fallback for tests/demos.

## Background Jobs

`worker.py` builds the Celery app via `shared_core.tasks.create_celery_app` and is importable with no broker. `run_evaluation_task` runs the full golden pipeline and persists the result via the active store; `run_evaluation_pipeline` is the pure, broker-free helper that the task and tests call directly.

## External Dependencies

| Service | Purpose | Default behavior |
|---------|---------|------------------|
| PostgreSQL 16 (pgvector) | Vector + run persistence | Optional; probed, falls back to in-memory |
| Redis 7 | Celery broker / backend | Optional; only contacted for async runs |
| OpenAI API | Real embeddings + generation | Optional; offline hash fallback otherwise |
| Anthropic API | Real generation | Optional |
| shared-core | config/db/redis/logging/errors/embeddings/vectorstore/evaljudge/docparse/llmmetrics/tasks | Editable dependency |

## Failure Handling

- `application_error_handler` converts any `BaseApplicationError` to structured JSON. Invalid chunk strategies raise a typed `ValidationError` → 400.
- The health endpoint catches DB/Redis failures independently and reports `degraded` rather than crashing.
- Generation's LLM path records errors into telemetry and falls back to the offline extractive answer rather than raising to the caller.
- The DB store rolls back and re-raises on write failure; the worker's persistence is best-effort (a persistence failure does not fail the eval).

See [failure-modes.md](failure-modes.md) for the full catalogue.
