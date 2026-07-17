# Semantic Talent Match Engine

AI-powered system matching job descriptions to resumes using semantic search, cross-encoder reranking, and explainable composite scoring.

## Quick Start

```bash
docker compose build
docker compose up -d
```

Open [http://localhost:3000](http://localhost:3000) to search candidates, or go to `/review` to upload PDF resumes for detailed compatibility analysis.

## Local Development

```bash
# Terminal 1 — Backend
cd backend
uv sync
uv run python3 ../scripts/generate_sample_data.py
uv run uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
```

First startup builds a FAISS index and downloads ~90MB embedding model. Subsequent starts load from disk.

## Features

- **Semantic Search** — Paste a JD, get ranked candidates from the indexed resume pool
- **Resume Analysis** — Upload 1–50 PDFs against a JD for skill gaps and improvement suggestions
- **Hybrid Retrieval** — Dense (FAISS) + sparse (BM25+) via Reciprocal Rank Fusion
- **Cross-Encoder Reranking** — Pairwise relevance scoring with circuit breaker for reliability
- **Explainable Scores** — Template-based or LLM-generated (Qwen2.5-1.5B) match explanations
- **Skill Graph** — Ontology-based related-skill scoring (e.g., Python → Django)
- **Health Monitoring** — System status page with component and circuit breaker state

## Tech Stack

| Layer | Technology |
|-------|------------|
| Search | FAISS (HNSW/FlatIP/IVFFlat), BM25+, RRF fusion |
| Embedding | SentenceTransformer `all-MiniLM-L6-v2` (384-dim) |
| Reranking | Cross-Encoder `ms-marco-MiniLM-L-6-v2` |
| LLM | Qwen2.5-1.5B-Instruct (optional, ~3GB) |
| Backend | FastAPI + uvicorn (Python ≥3.12) |
| Frontend | Next.js 14 + Tailwind CSS |
| Storage | SQLite, FAISS index on disk |

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | System status, model loaded, index size, circuit breaker |
| POST | `/search` | Match JD against all indexed resumes |
| POST | `/rank` | Rerank specific resume IDs |
| POST | `/analyze` | Analyze one PDF resume against a JD |
| POST | `/analyze/batch` | Analyze 1–50 PDF resumes |
| POST | `/explain` | Generate match explanation for one resume |

## Project Structure

```
backend/app/     — FastAPI + ML pipeline (analysis, embedding, retrieval, reranking, explanation)
frontend/src/    — Next.js pages and components
scripts/         — Index builder, evaluation, data generation
tests/           — 20 test files, 180+ tests
```

## Further Reading

See [ARCHITECTURE.md](ARCHITECTURE.md) for complete documentation: pipeline internals, module reference, scoring formulas, configuration, evaluation metrics, and design rationale.

## License

MIT
