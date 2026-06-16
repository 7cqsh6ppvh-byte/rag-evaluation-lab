# Failure Modes & Mitigations — RAG Evaluation Lab

Anticipated failure modes, how they surface, how they're handled today, and what's deferred. "Handled" means implemented in this codebase; "Mitigation" means recommended operational practice; "Future" means roadmap.

---

## 1. Database unavailable

- **Cause**: No Postgres, wrong `DATABASE_URL`, driver not installed, or connect timeout.
- **Impact**: Eval runs can't persist.
- **Detection**: `db.check_db()` logs a warning; `/health` reports `database: offline`, `status: degraded`.
- **Handled**: The 2-second probe falls back to `InMemoryEvalStore`. The API, runner, demo, and tests all run with no database — persistence is simply in-memory and per-process.

---

## 2. No API keys / LLM SDK missing

- **Cause**: `OPENAI_API_KEY`/`ANTHROPIC_API_KEY` unset, or `openai`/`anthropic` not installed.
- **Impact**: Real generation/embeddings unavailable.
- **Detection**: Provider raises `ImportError` / no key.
- **Handled**: Embeddings fall back to `HashFallbackProvider`; generation's `generate_answer_llm` catches `ImportError`/exceptions, records the error in telemetry, and returns the deterministic extractive answer. The caller never crashes.

---

## 3. Offline embeddings rank poorly

- **Cause**: `HashFallbackProvider` produces near-orthogonal vectors with no semantic structure.
- **Impact**: Lower hit rate than real embeddings; the correct chunk may miss the top-k.
- **Detection**: Hit rate noticeably below what real embeddings achieve; the bundled baseline (~0.40) reflects this.
- **Handled**: Documented as a known limitation; the baseline is calibrated to the offline path so the CI gate is stable. **Mitigation**: set `OPENAI_API_KEY` for semantically meaningful retrieval and re-baseline.

---

## 4. Chunk-id collision

- **Cause**: Multiple documents sharing a `source` could produce identical chunk ids, and the vector store keys by id (later writes overwrite earlier ones).
- **Impact**: Silent under-indexing — `count()` far below the real chunk count, collapsing retrieval to a few records.
- **Detection**: `IngestionResult.indexed` ≪ expected; near-zero hit rate.
- **Handled**: Chunk ids are derived from a per-document key (`id`/`source`), not the shared `source`. Regression-tested in `test_ingestion.py::test_chunk_ids_are_unique` and `test_retrieval.py::test_ids_unique_across_documents`.

---

## 5. Dataset contamination

- **Cause**: Gold contexts indexed verbatim as the corpus (self-contained mode) make hit rate trivially high.
- **Impact**: Scores near 1.0 hide real retrieval degradation.
- **Detection**: Uniform near-perfect hit rate across all strategies.
- **Mitigation**: Use a distinct corpus from the goldens for meaningful evaluation (the bundled `sample_corpus` paraphrases rather than copying). Self-contained mode is for smoke testing only and is labeled as such.

---

## 6. Invalid request input

- **Cause**: Unknown chunk strategy, malformed body.
- **Impact**: Could 500 with a raw traceback.
- **Detection**: 4xx/5xx responses.
- **Handled**: Unknown chunk strategies raise a typed `ValidationError` → HTTP 400 with `{"error": "VALIDATION_ERROR"}`; Pydantic validates request shapes (422 on type errors). `GET /eval/results/{id}` returns 404 for unknown ids. Covered in `test_api.py`.

---

## 7. Database write failure

- **Cause**: Constraint violation, connection drop mid-write.
- **Impact**: A run could be partially written.
- **Detection**: Exception during `save_run`.
- **Handled**: `DatabaseEvalStore.save_run` rolls back and re-raises (tested via a boom-session). The Celery worker treats persistence as best-effort so a storage failure doesn't fail the eval itself.

---

## 8. Async runs with no broker

- **Cause**: `POST /eval/run/async` dispatched without Redis running.
- **Impact**: The dispatch fails.
- **Detection**: Connection error at `.delay()`.
- **Handled**: The synchronous `/eval/run` needs no broker; the worker module imports with no broker and `run_evaluation_pipeline` runs the pipeline directly (tested). **Mitigation**: start Redis + a Celery worker before using the async endpoint.

---

## 9. LLM rate limits / cost spikes (real path)

- **Cause**: Bulk evaluation firing many provider calls.
- **Impact**: 429s, partial runs, unexpected spend.
- **Detection**: Provider 429s; rising `estimated_cost` in `shared_core.llmmetrics` telemetry.
- **Mitigation**: Throttle via `shared_core.ratelimit`; run via the Celery worker to bound concurrency; monitor the cost telemetry. **Future**: a local-model judge to make bulk judging cost-free.

---

## 10. Stale CI baseline

- **Cause**: Baseline not updated after an intentional metric change, or updated carelessly.
- **Impact**: Gate over-triggers (blocks good changes) or under-triggers (masks regressions).
- **Detection**: Gate failures that don't reflect real regressions, or accepted PRs that lowered scores.
- **Handled**: `rag-eval-gate --update-baseline` makes baseline updates explicit and reviewable (the baseline is a committed JSON file). **Mitigation**: treat baseline changes as deliberate, reviewed commits.
