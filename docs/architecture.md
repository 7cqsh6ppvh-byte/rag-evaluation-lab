# Architecture

## System Overview

RAG Evaluation Lab is a testing harness for quantifying the quality of Retrieval-Augmented Generation pipelines. Rather than deploying a production RAG system, it provides the instrumentation layer: ingest documents, chunk them, embed them, store vectors, retrieve against queries, generate answers, then score everything against golden question datasets with known-correct answers.

The system is designed as a pipeline of composable modules — each stage (ingestion, chunking, retrieval, generation, evaluation, reporting) is a separate Python module that can be tested, swapped, or configured independently. This modularity enables the core use case: comparing different configurations (chunk sizes, retrieval strategies, embedding models) against the same golden dataset and producing quantitative comparison reports.

## Component Map

| Module | File | Responsibility |
|--------|------|----------------|
| **API Layer** | `src/rag_lab/main.py` | FastAPI application, health endpoint, dependency initialization (DB, Redis) |
| **Configuration** | `src/rag_lab/config.py` | `AppConfig` extending `shared_core.config.BaseAppConfig` — loads env vars |
| **Error Handling** | `src/rag_lab/errors.py` | `application_error_handler` — converts `BaseApplicationError` to structured JSON |
| **Retrieval** | `src/rag_lab/retrieval.py` | `MockVectorSearchEngine` — keyword-overlap scoring, returns ranked top-k results |
| **Generation** | `src/rag_lab/generation.py` | `RAGAnswerGenerator` — synthesizes answers from retrieved contexts with citations |
| **Evaluation** | `src/rag_lab/evals.py` | `calculate_retrieval_hit_rate()`, `calculate_answer_groundedness()` — scoring functions |
| **Reporting** | `src/rag_lab/reports.py` | `EvaluationReporter` — generates markdown tables from eval run results |
| **Background Tasks** | `src/rag_lab/worker.py` | Celery app configuration and task definitions |
| **Shared Core** | `../shared-core/` | `DatabaseManager`, `RedisManager`, `setup_logging`, `BaseAppConfig`, `BaseApplicationError` |

### Planned Modules (Not Yet Implemented)

| Module | Planned Location | Responsibility |
|--------|------------------|----------------|
| **Ingestion** | `src/rag_lab/ingestion/` | Document loading from files, URLs, or document-intelligence-pipeline output |
| **Chunking** | `src/rag_lab/chunking/` | Multiple strategies: fixed-size, sentence-boundary, recursive, sliding window |
| **Embedding** | `src/rag_lab/embedding/` | OpenAI embedding API calls, batch embedding, dimension configuration |
| **Golden Datasets** | `src/rag_lab/datasets/` | YAML-defined golden question sets with expected contexts and answers |

## Data Flow

```mermaid
sequenceDiagram
    participant User
    participant API as FastAPI (main.py)
    participant Ret as MockVectorSearchEngine
    participant Gen as RAGAnswerGenerator
    participant Eval as evals.py
    participant Rpt as EvaluationReporter

    Note over User,Rpt: Current Demo Flow (run_demo.py)

    User->>Ret: Initialize with corpus docs
    User->>User: Define golden question set
    
    loop For each golden question
        User->>Ret: query(text, k=2)
        Ret->>Ret: Score each doc by word overlap
        Ret-->>User: Top-k ranked results [{content, score}]
        
        User->>Gen: generate_answer(query, retrieved_contexts)
        Gen->>Gen: Concatenate context, extract citation snippets
        Gen-->>User: {answer, citations[]}
        
        User->>Eval: calculate_retrieval_hit_rate(retrieved, gold_contexts)
        Eval-->>User: hit_rate (0.0 - 1.0)
        
        User->>Eval: calculate_answer_groundedness(answer, retrieved)
        Eval-->>User: groundedness (0.0 - 1.0)
    end

    User->>Rpt: generate_report(all_results)
    Rpt-->>User: Markdown table string
```

### Planned Data Flow (Full Implementation)

```mermaid
sequenceDiagram
    participant Client
    participant API as FastAPI
    participant Ingest as Ingestion Module
    participant Chunk as Chunking Strategy
    participant Embed as Embedding API
    participant PGV as pgvector
    participant Ret as Vector Search
    participant Gen as LLM Generation
    participant Eval as Eval Scoring
    participant DB as PostgreSQL
    participant Worker as Celery Worker

    Note over Client,Worker: Ingestion Path
    Client->>API: POST /ingest {document}
    API->>Worker: dispatch ingestion task
    Worker->>Ingest: load document
    Ingest->>Chunk: split into chunks
    Chunk->>Embed: generate embeddings
    Embed->>PGV: store vectors + metadata

    Note over Client,Worker: Evaluation Path
    Client->>API: POST /eval/run {golden_dataset_id}
    API->>Worker: dispatch eval run
    loop For each golden question
        Worker->>Ret: vector similarity search
        PGV-->>Ret: top-k chunks
        Worker->>Gen: generate answer from chunks
        Worker->>Eval: score hit_rate, groundedness, citations
    end
    Worker->>DB: persist eval results
    Client->>API: GET /eval/report/{run_id}
    API-->>Client: markdown report
```

## Storage Model

### Current State

No database tables are defined yet. The `DatabaseManager` from shared-core is initialized in `main.py` and used only for the health check (`SELECT 1`).

### Planned Schema

```sql
-- Document chunks with vector embeddings
CREATE TABLE chunks (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL,
    content     TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    strategy    VARCHAR(50) NOT NULL,      -- 'fixed_500', 'sentence', 'recursive_1000'
    embedding   vector(1536),              -- pgvector column (OpenAI text-embedding-3-small)
    token_count INTEGER,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX ON chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Golden question datasets
CREATE TABLE golden_questions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_name    VARCHAR(100) NOT NULL,
    query           TEXT NOT NULL,
    gold_contexts   JSONB NOT NULL,        -- array of expected context strings
    expected_answer TEXT,
    metadata        JSONB DEFAULT '{}'
);

-- Evaluation run results
CREATE TABLE eval_runs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_name    VARCHAR(100) NOT NULL,
    chunk_strategy  VARCHAR(50),
    retrieval_k     INTEGER DEFAULT 5,
    started_at      TIMESTAMPTZ DEFAULT NOW(),
    completed_at    TIMESTAMPTZ,
    status          VARCHAR(20) DEFAULT 'running'
);

-- Per-question eval scores
CREATE TABLE eval_scores (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id              UUID REFERENCES eval_runs(id),
    question_id         UUID REFERENCES golden_questions(id),
    retrieval_hit_rate  FLOAT,
    answer_groundedness FLOAT,
    citation_coverage   FLOAT,
    hallucination_flag  BOOLEAN,
    latency_ms          INTEGER,
    cost_usd            FLOAT,
    retrieved_chunks    JSONB,
    generated_answer    TEXT
);
```

## Background Jobs

### Current Implementation

`worker.py` configures a Celery app connected to Redis as both broker and result backend. It contains only a placeholder task (`sample_background_task`).

```python
celery_app = Celery(config.APP_NAME, broker=config.REDIS_URL, backend=config.REDIS_URL)
```

Configuration: JSON serialization, UTC timezone.

### Planned Tasks

| Task | Description | Trigger |
|------|-------------|---------|
| `run_evaluation` | Execute a full eval run against a golden dataset | `POST /eval/run` |
| `ingest_document` | Chunk, embed, and store a document | `POST /ingest` |
| `batch_embed` | Generate embeddings for a batch of chunks | Internal (called by ingestion) |
| `generate_comparison_report` | Compare metrics across multiple eval runs | `POST /eval/compare` |

## External Dependencies

| Service | Purpose | Current Status |
|---------|---------|----------------|
| **PostgreSQL 16 (pgvector)** | Vector storage + relational metadata | Docker Compose, health-checked |
| **Redis 7** | Celery broker + result backend | Docker Compose, health-checked |
| **OpenAI API** | Embedding generation (`text-embedding-3-small`) | Env var defined, not yet called |
| **Anthropic API** | Optional alternate LLM for generation | Env var defined, not yet called |
| **shared-core** | Config, database, Redis, logging, errors | Installed as editable package |

## Failure Handling

### Current Error Propagation

```mermaid
graph LR
    ERR["BaseApplicationError raised"] --> HANDLER["application_error_handler()"]
    HANDLER --> JSON["JSONResponse {error, message, status}"]
    
    DBFAIL["DB connection fails"] --> HEALTH["health_check()"]
    HEALTH --> DEG["status: degraded"]
    
    REDISFAIL["Redis ping fails"] --> HEALTH
```

The `application_error_handler` in `errors.py` catches any `BaseApplicationError` (from shared-core) and returns a structured JSON response with the error code, message, and HTTP status code. Database and Redis failures are caught independently in the health endpoint — neither causes a crash; they set `status: "degraded"`.

### Gaps

- No retry logic on embedding API calls (planned)
- No circuit breaker for external LLM calls (planned)
- No dead letter queue for failed Celery tasks
- Retrieval engine does not raise on empty results — returns empty list silently

## Security Boundaries

See [security.md](security.md) for detailed analysis. Key boundaries:

- **Trusted zone**: Application code, shared-core, PostgreSQL, Redis (all local Docker)
- **Semi-trusted zone**: Documents ingested for evaluation (could contain adversarial content)
- **Untrusted zone**: External LLM API responses (could hallucinate citations or inject content)
- **Network boundary**: API server on port 8000 (no auth currently), PostgreSQL on 5432, Redis on 6379 — all exposed on localhost only via Docker
