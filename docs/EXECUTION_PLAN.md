# Execution Plan — RAG Evaluation Lab

The as-built plan: what was implemented, in what order, why, and how it was verified. This is the authoritative record of the completed build (the earlier `implementation_plan.md` is the original aspirational sketch and uses module names that differ from the final layout).

## Goal

Take the project from a ~60–75% skeleton (mock retrieval, two scoring functions, a demo, one test) to a fully-implemented, comprehensively-tested, well-documented RAG evaluation harness — offline-first, real-when-keyed, built on `shared-core`.

## Constraints (hard rules)

- Runs and tests with **no** database, API keys, or network. Deterministic offline defaults; real OpenAI/Anthropic + pgvector when configured.
- Reuse `shared-core` (v1.3.0); do not re-mock what it provides. No `torch`/`sentence-transformers`.
- DB persistence by default with graceful in-memory fallback (availability probe).
- Real Celery worker task; importable with no broker.
- Comprehensive tests (unit/integration/API/worker + golden-output regression). Comprehensive docs.

## Workstreams

### 1. Retrieval (real, over shared-core)

- Replace the character-overlap `MockVectorSearchEngine` with `VectorSearchEngine`: embed via `shared_core.embeddings.get_embedding_provider` (hash fallback offline), store/search via `shared_core.vectorstore.get_vector_store` (in-memory offline, pgvector when a `DatabaseManager` is set).
- Keep `MockVectorSearchEngine` as a back-compat alias.
- **Key fix**: derive chunk ids from a per-document key so documents sharing a `source` don't overwrite each other in the id-keyed store.

### 2. Ingestion pipeline

- `IngestionPipeline` / `chunk_documents`: corpus → `shared_core.docparse.chunk_text` (fixed/semantic/structural) → SHA-256 dedup (`compute_hash`) → embed → index. Plus an offline directory-ingest helper using `get_parser`.

### 3. Judges + golden baselines

- Preserve `calculate_retrieval_hit_rate` / `calculate_answer_groundedness` verbatim; add `calculate_citation_coverage`.
- Implement `RetrievalHitRateJudge`, `AnswerGroundednessJudge`, `CitationCoverageJudge` as registered `shared_core.evaljudge.Judge` subclasses wrapping the baselines (reusing `CitationJudge`).
- Golden-output tests assert judge score == baseline value.

### 4. Generation + cost/latency

- `RAGAnswerGenerator.generate_answer` unchanged (golden baseline); add `generate_answer_llm` with the `mocked_response` short-circuit → `LLMClientFactory` → graceful offline fallback, recording `shared_core.llmmetrics`.

### 5. Runner, comparison, gate

- `GoldenRunner.run` orchestrates ingest → retrieve → generate → judge → aggregate (metrics + telemetry).
- `compare_strategies` runs the same goldens under two configs and diffs metrics.
- `gate.check_regression` + saved `baseline_metrics.json` + `rag-eval-gate` CLI (non-zero exit on regression).

### 6. Persistence

- `EvalRunRow` ORM (shared-core `Base` + mixins); `InMemoryEvalStore` + `DatabaseEvalStore` (same interface); `db.check_db` 2s probe + `build_store` fallback; alembic `0001_initial_eval_runs`.

### 7. API + worker

- Endpoints: `/ingest`, `/query`, `/eval/run`, `/eval/run/async`, `/eval/results`, `/eval/results/{id}`, `/eval/compare` (GET+POST), `/health`. Lifespan DB probe selects the backend.
- Worker: `run_evaluation_task` via `create_celery_app` + importable `run_evaluation_pipeline`.

### 8. Datasets, spine, docs

- Clean `golden_questions.jsonl` (10 Q); enriched `sample_corpus` so gold contexts are retrievable; `baseline_metrics.json`.
- Spine: `pyproject.toml` (extras: db/llm/dev + `rag-eval-gate` script), `requirements.txt`, Makefile, ruff/pytest config, docker-compose fix, CI runs the gate.
- Docs: README, AGENTS.md, architecture/design-decisions/failure-modes/roadmap/security + this plan.

## Verification

1. `python -m venv .venv`; install `shared-core[dev,docparse]` + numpy, then the project `[dev]`, plus alembic/croniter.
2. `ruff format` + `ruff check` on `src/rag_lab tests examples` — clean.
3. `pytest -q` — all tests pass (117), fully offline.
4. `examples/run_demo.py` — exits 0.
5. `alembic upgrade head` against SQLite — creates `eval_runs`.

## Known limitations (carried, documented)

- Offline hash embeddings are deterministic but not semantic → offline hit rate ~0.40 over the bundled corpus (rises with real embeddings).
- Groundedness is a lexical heuristic (golden baseline); LLM-as-judge is roadmap.
- Async endpoint needs a broker; everything else is broker-free.
