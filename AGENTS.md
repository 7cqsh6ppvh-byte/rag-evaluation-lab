# AGENTS.md — RAG Evaluation Lab

## What This Is

RAG Evaluation Lab is a testing harness for measuring the quality of Retrieval-Augmented Generation pipelines. It scores retrieval accuracy (did the right chunks come back?), answer groundedness (is the answer actually supported by retrieved context?), and citation coverage (do the citations reference real sources?). Currently at skeleton stage with mock retrieval, basic eval functions, a runnable demo, and a health-check API. The next phase adds real pgvector search, chunking strategies, golden dataset management, and full evaluation API endpoints.

## Commands

Run from `rag-evaluation-lab/`:

```bash
make install          # pip install -e ../shared-core && pip install -r requirements.txt
make dev              # python src/rag_lab/main.py (uvicorn on port 8000)
make test             # pytest
make lint             # ruff check .
make format           # ruff format .
make typecheck        # pyright src/
make docker-up        # docker compose up -d (PostgreSQL pgvector + Redis)
make docker-down      # docker compose down
make demo             # python examples/run_demo.py
make clean            # remove __pycache__, .pytest_cache, etc.
```

**Order matters:** `make install` first — it installs shared-core as an editable package.

## Entry Point

`src/rag_lab/main.py` — FastAPI application.

- Imports: `AppConfig` from `rag_lab.config`, `application_error_handler` from `rag_lab.errors`
- Shared-core: `setup_logging`, `DatabaseManager`, `RedisManager`, `BaseApplicationError`
- Creates `FastAPI(title="rag-evaluation-lab", version="0.1.0")`
- Registers global exception handler for `BaseApplicationError`
- Single endpoint: `GET /health` — checks database and Redis connectivity
- Runs via: `uvicorn.run("rag_lab.main:app", host="0.0.0.0", port=8000, reload=config.DEBUG)`

## Source Modules

| File | Purpose |
|------|---------|
| `src/rag_lab/__init__.py` | Package marker, docstring only |
| `src/rag_lab/main.py` | FastAPI app, health endpoint, DB/Redis init |
| `src/rag_lab/config.py` | `AppConfig(BaseAppConfig)` — extends shared-core config, sets `APP_NAME = "rag-evaluation-lab"` |
| `src/rag_lab/errors.py` | `application_error_handler()` — converts `BaseApplicationError` to JSON responses |
| `src/rag_lab/retrieval.py` | `MockVectorSearchEngine` — keyword-overlap scoring against an in-memory corpus, returns top-k results |
| `src/rag_lab/generation.py` | `RAGAnswerGenerator` — stub that concatenates retrieved context into an answer with citation snippets |
| `src/rag_lab/evals.py` | `calculate_retrieval_hit_rate()` — checks if gold contexts appear in retrieved results; `calculate_answer_groundedness()` — word-overlap groundedness score |
| `src/rag_lab/reports.py` | `EvaluationReporter` — generates markdown table reports from eval run results |
| `src/rag_lab/worker.py` | Celery app with `sample_background_task()` placeholder |

## Docker Services

From `docker-compose.yml`:

| Service | Image | Port | Purpose |
|---------|-------|------|---------|
| `postgres` | `pgvector/pgvector:pg16` | 5432 | Vector storage + relational metadata |
| `redis` | `redis:7-alpine` | 6379 | Celery broker + result backend |

Container names use `template_` prefix (inherited from template, should be renamed to `rag_lab_`).

## Layout

```
rag-evaluation-lab/
├── .env.example              # Environment variable template
├── .github/workflows/ci.yml  # CI: ruff check, ruff format --check, pytest
├── docker-compose.yml        # pgvector + Redis
├── Makefile                  # Standard targets
├── pyproject.toml            # Project metadata (description still template placeholder)
├── pyrightconfig.json        # Pyright basic mode, Python 3.10
├── pytest.ini                # testpaths = tests, verbose
├── requirements.txt          # fastapi, uvicorn, pydantic, httpx, sqlalchemy, redis, celery, pyyaml, loguru
├── ruff.toml                 # E,W,F,I,C,B rules; line-length 88; double quotes
├── src/rag_lab/
│   ├── __init__.py
│   ├── main.py               # FastAPI app entry
│   ├── config.py             # AppConfig
│   ├── errors.py             # Error handler
│   ├── retrieval.py          # MockVectorSearchEngine
│   ├── generation.py         # RAGAnswerGenerator
│   ├── evals.py              # Scoring functions
│   ├── reports.py            # EvaluationReporter
│   └── worker.py             # Celery worker
├── tests/
│   └── test_core.py          # Health endpoint test
├── examples/
│   └── run_demo.py           # Full eval cycle demo
└── docs/
    ├── architecture.md
    ├── design-decisions.md
    ├── failure-modes.md
    ├── roadmap.md
    └── security.md
```

## Current State

**Skeleton with functional evaluation primitives.** The project has:

- ✅ Working health endpoint with DB + Redis checks
- ✅ Mock vector search engine (keyword-overlap, not real embeddings)
- ✅ Two eval scoring functions (hit rate, groundedness)
- ✅ Answer generator stub with citation extraction
- ✅ Markdown report generator
- ✅ Runnable demo script with golden question set
- ✅ Celery worker infrastructure (placeholder task only)
- ❌ No real pgvector queries or embedding generation
- ❌ No chunking module
- ❌ No API endpoints beyond `/health`
- ❌ No persistent eval run storage
- ❌ `pyproject.toml` description is still template placeholder

## Key Dependencies

Beyond shared-core (`config`, `database`, `errors`, `logging`, `redis`):

| Package | Purpose |
|---------|---------|
| `celery>=5.3.0` | Background evaluation task execution |
| `sqlalchemy>=2.0.0` | Database session management (via shared-core `DatabaseManager`) |
| `redis>=5.0.0` | Celery broker connection |
| `pyyaml>=6.0.0` | Future: golden dataset definition files |
| `httpx>=0.24.0` | Future: embedding API and LLM API calls |
| `loguru>=0.7.0` | Structured logging (via shared-core `setup_logging`) |

**Not yet in requirements.txt but needed for full implementation:**

- `pgvector` — Python bindings for pgvector similarity search
- `openai` — Embedding generation (text-embedding-3-small/large)
- `tiktoken` — Token counting for chunking strategies
- `numpy` — Cosine similarity calculations

## When to Update This File

- When adding ingestion, chunking, or embedding modules to `src/rag_lab/`
- When new API endpoints are added beyond `/health`
- When `MockVectorSearchEngine` is replaced with real pgvector queries
- When golden dataset YAML format is defined
- When new eval metrics are added to `evals.py`
- When the Celery worker gets real evaluation tasks
- When `pyproject.toml` description is updated from template placeholder
- When Docker Compose container names are changed from `template_` prefix
