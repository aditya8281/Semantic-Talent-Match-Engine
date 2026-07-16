# Stage 1: Dependencies + index build
FROM python:3.12-slim AS builder

WORKDIR /app

RUN pip install --no-cache-dir -r backend/requirements.txt

# Pre-download models (cached in Docker layer)
RUN python3 -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"
RUN python3 -c "from sentence_transformers import CrossEncoder; CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')"

# Copy source + scripts
COPY backend/ backend/
COPY scripts/ scripts/

# Generate sample data + build FAISS index
RUN python3 scripts/generate_sample_data.py
RUN python3 scripts/build_index.py

# Stage 2: Runtime
FROM python:3.12-slim AS runtime

RUN groupadd -r app && useradd -r -g app -d /app -s /sbin/nologin app

WORKDIR /app

# Python-based healthcheck (avoids installing curl)
COPY --from=builder /usr/local/lib/python3.12/site-packages/ /usr/local/lib/python3.12/site-packages/
COPY --from=builder /root/.cache/ /root/.cache/
COPY --from=builder /usr/local/bin/ /usr/local/bin/
COPY --from=builder /app/backend/app/ app/
COPY --from=builder /app/backend/data/ data/
COPY --from=builder /app/data/processed/ data/processed/
COPY --from=builder /app/scripts/ scripts/

ENV PYTHONPATH=/app
ENV USE_LOCAL_LLM=false

USER app

HEALTHCHECK --interval=30s --timeout=5s \
  CMD python3 -c "import urllib.request; exit(0 if urllib.request.urlopen('http://localhost:'+__import__('os').environ.get('PORT','8000')+'/health').status == 200 else 1)"

CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
