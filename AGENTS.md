# AGENTS.md — RAG Evaluation Lab

## What This Is

RAG Evaluation Lab measures the quality of Retrieval-Augmented Generation pipelines: retrieval hit rate (did the right chunks come back?), answer groundedness (is the answer supported by retrieved context?), and citation coverage (do the citations trace to real sources?). It runs real embedding-backed retrieval, scores goldens with `shared_core.evaljudge` judges, persists runs, compares retrieval strategies, and gates CI on regressions. It is **offline-first**: everything runs and tests with no database, no API keys, and no network. Real OpenAI/Anthropic + pgvector paths activate when keys / a DB are present.

## Commands

Run from `rag-evaluation-lab/`:

```bash
make install          # pip install -e ../shared-core[docparse] && pip install -e ".[dev]"
make dev              # python src/rag_lab/main.py (uvicorn on port 8000)
make test             # pytest (117 tests, fully offline)
make lint             # ruff check src/rag_lab tests examples
make format           # ruff format src/rag_lab tests examples
make demo             # python examples/run_demo.py (exits 0)
make eval / make gate # rag-eval-gate (CI regression gate)
make migrate          # alembic upgrade head (requires a DB)
make worker           # celery -A rag_lab.worker worker
make docker-up        # docker compose up -d (pgvector + Redis)
```

**Order matters:** `make install` first — shared-core is an editable dependency.

## Entry Point

`src/rag_lab/main.py` — FastAPI app with a lifespan DB-availability probe (`rag_lab.db.check_db`) that selects the persistence backend (PostgreSQL when reachable, else in-memory). Endpoints: `/ingest`, `/query`, `/eval/run`, `/eval/run/async`, `/eval/results`, `/eval/results/{id}`, `/eval/compare` (GET + POST), `/health`.

## Source Modules

| File | Purpose |
|------|---------|
| `config.py` | `AppConfig(BaseAppConfig)` — sets `APP_NAME` |
| `errors.py` | Re-exports `application_error_handler` from shared-core |
| `retrieval.py` | `VectorSearchEngine` — embeds via `shared_core.embeddings`, stores/searches via `shared_core.vectorstore`; `MockVectorSearchEngine` is a back-compat alias |
| `ingestion.py` | `IngestionPipeline` / `chunk_documents` — corpus → `chunk_text` → SHA-256 dedup → embed → store |
| `evals.py` | Golden baselines (`calculate_*`) **and** registered judges (`RetrievalHitRateJudge`, `AnswerGroundednessJudge`, `CitationCoverageJudge`) |
| `generation.py` | `RAGAnswerGenerator` — offline extractive answer + `generate_answer_llm` (mocked_response short-circuit → LLMClientFactory → graceful fallback), records `shared_core.llmmetrics` |
| `runner.py` | `GoldenRunner`, `RetrievalConfig`, `compare_strategies`, dataset loaders |
| `gate.py` | `check_regression` / `save_baseline` / `load_baseline` — CI regression gate |
| `reports.py` | `EvaluationReporter` — per-question table + full run report (metrics + cost/latency) |
| `models.py` | `EvalRunRow` ORM (shared-core `Base` + UUID/timestamp mixins) |
| `store.py` | `InMemoryEvalStore` + `DatabaseEvalStore` (same interface) |
| `db.py` | DB-availability probe (bounded by `DB_POOL_TIMEOUT`) + `build_store` fallback |
| `worker.py` | Celery app via `create_celery_app`; `run_evaluation_task` + importable `run_evaluation_pipeline` |
| `cli.py` | `rag-eval-gate` entrypoint (run goldens + regression gate) |

## Datasets

| Path | Purpose |
|------|---------|
| `datasets/golden_questions.jsonl` | 10 golden Q/gold-context pairs |
| `datasets/sample_corpus/*.md` | Sample corpus (markdown, parsed offline) |
| `datasets/baseline_metrics.json` | Saved metric baseline for the CI gate |

## Shared-Core Usage

`config` (BaseAppConfig), `errors`, `logging`, `redis`, `health`, `database` (Base/DatabaseManager/mixins), `tasks` (create_celery_app), `embeddings` (get_embedding_provider, HashFallbackProvider, cosine_similarity), `vectorstore` (InMemoryVectorStore, PgVectorStore, get_vector_store), `docparse` (chunk_text, ChunkStrategy, compute_hash, get_parser), `evaljudge` (Judge, JudgeResult, register_judge, get_judge, CitationJudge), `llmmetrics` (LLMMetrics), `pricing` (calculate_cost), `llm` (LLMClientFactory), `testing` (MockDatabase, MockRedisClient). Do **not** re-mock what shared-core provides; do **not** add `sentence-transformers`/`torch`.

## Tests

`tests/` — `test_ingestion`, `test_retrieval`, `test_evals` (golden-output regression), `test_runner`, `test_gate`, `test_store` (in-memory + SQLite), `test_worker`, `test_generation`, `test_reports`, `test_api` (every endpoint), `test_cli`, `test_core` (integration). All offline via `shared_core.testing` mocks and SQLite. `conftest.py` provides `goldens`, `corpus`, `sample_corpus_docs`, `mock_db`, `mock_redis` fixtures.

## Current State

Fully implemented MVP: real retrieval, ingestion, judges, persistence (DB + in-memory), strategy comparison, CI gate, cost/latency reporting, full API, Celery worker, alembic migrations, comprehensive tests, and docs. Offline-first throughout.

## When to Update This File

- New modules / endpoints / judges / metrics
- Changes to the DB probe or store interface
- New datasets or baseline format changes
- New shared-core modules adopted
