# Stage 1: Dependencies + index build
FROM python:3.12-slim AS builder

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download models (cached in Docker layer)
RUN python3 -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"
RUN python3 -c "from sentence_transformers import CrossEncoder; CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')"

# Copy source + scripts + tests
COPY backend/ backend/
COPY scripts/ scripts/
COPY tests/ tests/

# Generate sample data + build FAISS index
RUN python3 scripts/generate_sample_data.py
RUN python3 scripts/build_index.py

# Stage 2: Runtime
FROM python:3.12-slim AS runtime

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

COPY --from=builder /usr/local/lib/python3.12/site-packages/ /usr/local/lib/python3.12/site-packages/
COPY --from=builder /root/.cache/ /root/.cache/
COPY --from=builder /usr/local/bin/ /usr/local/bin/
COPY --from=builder /app/backend/app/ app/
COPY --from=builder /app/backend/data/ data/
COPY --from=builder /app/data/processed/ data/processed/
COPY --from=builder /app/scripts/ scripts/
COPY --from=builder /app/tests/ tests/

ENV PYTHONPATH=/app
ENV USE_LOCAL_LLM=false

HEALTHCHECK --interval=30s --timeout=5s CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
