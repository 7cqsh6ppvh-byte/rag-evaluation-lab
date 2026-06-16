FROM python:3.12-slim

WORKDIR /app

# shared-core (with the docparse extra for the offline parsers/chunkers).
COPY shared-core/ /shared-core/
RUN pip install --no-cache-dir -e "/shared-core[docparse]"

# Project dependencies, then the package itself (editable, exposes rag-eval-gate).
COPY rag-evaluation-lab/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY rag-evaluation-lab/pyproject.toml ./pyproject.toml
COPY rag-evaluation-lab/src/ ./src/
COPY rag-evaluation-lab/datasets/ ./datasets/
RUN pip install --no-cache-dir -e .

# Offline-first: boots with no DB / Redis / API keys (in-memory fallback).
EXPOSE 8000
CMD ["uvicorn", "rag_lab.main:app", "--host", "0.0.0.0", "--port", "8000"]
