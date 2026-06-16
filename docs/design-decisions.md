# Design Decisions

Key architectural choices, in lightweight ADR form. These describe the system as built.

## ADR-1: Offline-first, real-when-keyed

- **Context**: The lab must run and be tested with no database, no API keys, and no network — yet still exercise real retrieval/generation when configured.
- **Choice**: Every external dependency has a deterministic offline default behind the same interface as its real counterpart. Embeddings default to `HashFallbackProvider`; the vector store defaults to `InMemoryVectorStore`; generation defaults to a deterministic extractive answerer (and the LLM path takes a `mocked_response` short-circuit, mirroring `llm-cost-latency-monitor/sdk.py`); persistence defaults to an in-memory store via a DB-availability probe.
- **Tradeoff**: Offline embeddings are not semantically meaningful (see ADR-3), so offline retrieval quality is lower than with real embeddings. The payoff is that the entire test suite, demo, and CI gate are fully reproducible with zero infrastructure and zero spend.

## ADR-2: Reuse shared-core, do not re-mock

- **Context**: Retrieval, embeddings, chunking, judging, cost math, and persistence are needed — all of which exist in `shared-core`.
- **Choice**: Build on `shared_core.{vectorstore, embeddings, docparse, evaljudge, llmmetrics, pricing, database, tasks, testing}` rather than reimplementing. The project owns only the *composition* (ingestion pipeline, runner, gate, stores, API).
- **Tradeoff**: A version coupling to shared-core, in exchange for one bug-fix location and consistent numeric behavior across the portfolio. Heavy ML deps (`torch`, `sentence-transformers`) are deliberately avoided.

## ADR-3: Real vector retrieval, deterministic offline embeddings

- **Context**: The original code used a character-overlap "cosine proxy" — not real retrieval. We want genuine cosine-similarity search but no heavy ML deps offline.
- **Choice**: `VectorSearchEngine` embeds via `shared_core.embeddings` and stores/searches via `shared_core.vectorstore` (cosine). Offline, `HashFallbackProvider` gives deterministic sha256-seeded vectors; with `OPENAI_API_KEY`, real embeddings are used with no call-site change.
- **Tradeoff**: Hash vectors are near-orthogonal, so offline ranking leans on lexical signal and hit rate over the bundled corpus is ~0.40 — honest and reproducible, not a ceiling. Documented as a known limitation.

## ADR-4: Judges wrap preserved golden baselines

- **Context**: We want the uniform `shared_core.evaljudge.Judge` interface, but must not let a refactor silently change scores.
- **Choice**: Keep `calculate_retrieval_hit_rate` / `calculate_answer_groundedness` / `calculate_citation_coverage` verbatim as the numeric source of truth, and implement `RetrievalHitRateJudge` / `AnswerGroundednessJudge` / `CitationCoverageJudge` as thin wrappers registered in the shared registry (reusing `CitationJudge` for marker presence). Golden-output tests assert judge score == baseline value.
- **Tradeoff**: Slight duplication (function + judge), bought back by a hard guarantee against score drift.

## ADR-5: Deterministic golden datasets over LLM-as-judge

- **Context**: RAG quality needs ground truth; LLM-as-judge is non-deterministic, costly, and circular.
- **Choice**: Golden question/gold-context pairs scored by mechanical metrics. LLM-as-judge is roadmap, not MVP.
- **Tradeoff**: Golden sets require curation and only measure what's defined, but produce the deterministic, reproducible scores a CI regression gate requires.

## ADR-6: Strategy comparison as a first-class operation

- **Context**: Chunk strategy/size is the biggest lever on retrieval quality; most pipelines hardcode one.
- **Choice**: `RetrievalConfig` parameterizes the run; `compare_strategies` runs the *same* goldens under two configs and diffs per-metric scores, naming a winner. Exposed via `GET/POST /eval/compare`.
- **Tradeoff**: Two full runs per comparison (more compute), but the diff is the core value of an eval lab.

## ADR-7: CI regression gate at the aggregate-metric level

- **Context**: A pipeline change that quietly drops hit rate should fail CI like a broken test.
- **Choice**: `gate.check_regression` compares a run to a saved JSON baseline and returns a non-zero exit when any tracked metric drops by more than a threshold. Shipped as the `rag-eval-gate` CLI and a CI step. Complements `shared_core.evaljudge.DriftDetector` (per-result) with an aggregate-metric gate.
- **Tradeoff**: A baseline must be curated and updated intentionally (`--update-baseline`); a stale baseline can mask or over-trigger. Threshold is configurable.

## ADR-8: DB-by-default persistence with in-memory fallback

- **Context**: Runs should persist in production but tests/demo must need no database.
- **Choice**: A 2-second DB-availability probe (`db.check_db`) selects `DatabaseEvalStore` (SQLAlchemy, pgvector image) when reachable, else `InMemoryEvalStore`. Both implement the same interface; alembic provisions `eval_runs`.
- **Tradeoff**: Two store implementations to keep in sync, verified by running the DB store against SQLite in tests.

## ADR-9: Backward-compatible `MockVectorSearchEngine`

- **Context**: Existing imports/tests reference `MockVectorSearchEngine`.
- **Choice**: Retain it as a thin alias over the real `VectorSearchEngine` (offline) rather than deleting it.
- **Tradeoff**: A slightly misleading name kept for compatibility; documented as an alias.
