FROM python:3.10-slim

WORKDIR /app

COPY shared-core/ /shared-core/
RUN pip install -e /shared-core

COPY rag-evaluation-lab/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY rag-evaluation-lab/src/ ./src/

CMD ["uvicorn", "src.rag_lab.main:app", "--host", "0.0.0.0", "--port", "8000"]
