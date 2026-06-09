# Implementation Plan - RAG Evaluation Lab

This document details the step-by-step technical implementation plan and development milestones for **RAG Evaluation Lab**.

---

## 1. Project Goal
A testing and scoring harness that evaluates retrieval quality, citation accuracy, and response groundedness against golden datasets using LLM-as-a-judge patterns.

---

## 2. Architecture & Component Map

The repository is structured as a standalone project conforming to operator workspace standards. The core module responsibilities are mapped below:

### 2.1 File Map & Responsibilities
* **`src/rag_lab/evaluator.py`**: Executes evaluation runs, comparing pipeline generated answers against golden criteria.
* **`src/rag_lab/metrics.py`**: Implements hit-rate, MRR, answer groundedness, and citation coverage scoring logic.
* **`src/rag_lab/generator.py`**: Optional synthesis module to generate synthetic test query datasets from source document chunks.
* **`src/rag_lab/reports.py`**: Generates structured Markdown/JSON reports summarizing RAG performance scores.

### 2.2 Shared Core Dependencies
This service imports standard layers from `shared-core` (sibling dependency library):
* `shared_core.config.BaseAppConfig`: Settings parsing, reading configs from `.env`.
* `shared_core.database.DatabaseManager`: SQL database engine instantiation and session factories.
* `shared_core.redis.RedisManager`: Caching connections and health checks.
* `shared_core.logging.setup_logging`: Structured log formats and correlation ID tracing.
* `shared_core.errors.BaseApplicationError`: Exception mapping and global handlers.

---

## 3. Database Schema & Data Models

### 3.1 Data Schema
PostgreSQL: `golden_queries` (id, query, expected_answer, expected_contexts), `eval_runs` (id, run_timestamp, retrieval_strategy, chunk_size, avg_hit_rate, avg_groundedness, avg_latency_ms), `eval_results` (id, run_id, query_id, generated_answer, hit_rate, groundedness_score, latency_ms).
Redis: Execution queue state manager.

### 3.2 Redis Storage & Caching Patterns
* Caching: Utilizing `@cache` decorator with prefix keys.
* Concurrency: Lock critical tasks using `RedisLock` context managers.

---

## 4. Step-by-Step Implementation Sequence

The project development checklist is ordered into six milestones:

- `[ ]` **Milestone 1 (Design): Define RAG metrics formulas (MRR, groundedness) and dataset schema.**
- `[ ]` **Milestone 2 (Skeleton): Setup scoring interfaces and database migrations for evaluation tracking.**
- `[ ]` **Milestone 3 (Core Loop): Build judge-agent evaluator scoring answers using LLM API judges.**
- `[ ]` **Milestone 4 (Reliability): Implement token retry logic and caching to minimize judge evaluation costs.**
- `[ ]` **Milestone 5 (Showcase): Run pipeline comparing chunk sizes and output detailed comparative metrics markdown.**
- `[ ]` **Milestone 6 (Publish): Document metrics definitions, judge prompts, and golden query datasets.**

---

## 5. Standard Makefile & Developer Commands

```bash
make install          # Set up virtual environment and local editable package
make dev              # Boot the microservice API server locally
make test             # Run local pytest / jest test suites
make lint             # Execute Ruff checks / ESLint verifications
make format           # Standardize style formatting
make typecheck        # Verify static types (Pyright / TypeScript)
make docker-up        # Spawn isolated local PostgreSQL and Redis service containers
make docker-down      # Teardown the isolated local containers stack
make demo             # Execute the runnable demo workflow
make clean            # Remove caches and temporary files
```

---

## 6. Verification & Testing Plan

### 6.1 Automated Tests
* **Core Logic Verification**: Tests for metric scoring algorithms, LLM judge mock responses, and report generator formatting.
* **Type Safety & Style**: Run `make typecheck` and `make lint` as a pipeline validation hook.
* **Mock Environments**: Utilize `MockDatabase` and `MockRedisClient` inside `tests/conftest.py` to assert correct lifecycle transactions without depending on live network services.

### 6.2 Manual Verification
* Deploy local PostgreSQL and Redis containers with `make docker-up`.
* Execute the runnable script demo `make demo` and review Loguru stdout records.
