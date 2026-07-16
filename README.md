# Semantic Talent Match Engine

AI-powered retrieval and ranking system matching job descriptions with candidate resumes using semantic search, cross-encoder reranking, and explainable matching.

## Quick Start

```bash
docker compose build
docker compose up -d
```

Open http://localhost:3000, paste a job description, and search.

## Local Development (without Docker)

```bash
# Requires: Python ≥3.12, Node.js 18+, uv
cd backend
uv sync                          # Install Python deps
uv run python3 ../scripts/generate_sample_data.py   # Create sample resumes
uv run uvicorn app.main:app --reload --port 8000
```

In another terminal:

```bash
cd frontend
npm install
npm run dev    # → http://localhost:3000
```

On first startup the backend builds the FAISS index (downloads sentence-transformers, ~90MB). Subsequent starts load from disk.

## Architecture

```
┌─────────────────┐     ┌─────────────────┐
│   Frontend       │     │    Backend       │
│   Next.js 14     │────▶│   FastAPI        │
│   Port 3000      │     │   Port 8000      │
└─────────────────┘     └────────┬────────┘
                                 │
                    ┌────────────┴────────────┐
                    │  ML Pipeline (in-process)│
                    │  ┌──────┐ ┌──────────┐   │
                    │  │FAISS │ │Cross-    │   │
                    │  │Index │ │Encoder   │   │
                    │  └──────┘ └──────────┘   │
                    │  ┌──────┐ ┌──────────┐   │
                    │  │SQLite│ │(Optional)│   │
                    │  │      │ │Local LLM │   │
                    │  └──────┘ └──────────┘   │
                    └─────────────────────────┘
```

## Pipeline

1. **Text Cleaning** — Resume fields (skills, education, experience) cleaned and combined
2. **Embedding** — SentenceTransformer (`all-MiniLM-L6-v2`) converts resumes to 384-dim vectors
3. **Vector Search** — FAISS `IndexFlatIP` retrieves top-100 candidates via cosine similarity
4. **Reranking** — Cross-encoder (`ms-marco-MiniLM-L-6-v2`) scores each (JD, resume) pair
5. **Explanation** — Template-based or LLM-generated explanation of match quality

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | System status, model loaded, index size |
| POST | `/search` | Match a JD against all indexed resumes |
| POST | `/rank` | Rerank a specific set of resume IDs |
| POST | `/explain` | Generate a match explanation for one resume |

### GET /health

```json
// Response 200
{
  "status": "ok",
  "models_loaded": true,
  "index_size": 96,
  "llm_available": false
}
```

### POST /search

```json
// Request
{ "job_description": "Looking for a data scientist with Python and ML experience" }

// Response 200 — top 10 ranked candidates
{
  "results": [
    {
      "resume_id": "res_042",
      "score": 0.87,
      "rank": 1,
      "category": "DATA SCIENCE",
      "skills": "Python, Machine Learning, SQL, TensorFlow",
      "education": "MS in Computer Science",
      "experience": "5 years building ML models at a fintech startup"
    }
  ]
}
```

### POST /rank

```json
// Request — rerank specific resumes against a JD
{
  "job_description": "Need a React developer with TypeScript",
  "resume_ids": ["res_001", "res_015", "res_032"]
}

// Response 200
{ "results": [ /* same shape as /search */ ] }
```

### POST /explain

```json
// Request
{
  "job_description": "Senior data scientist with NLP experience",
  "resume_id": "res_042",
  "score": 0.85
}

// Response 200
{
  "explanation": "Candidate demonstrates strong data science experience. Matches 8 of 10 key skill areas.",
  "key_strengths": ["python", "machine learning", "nlp", "deep learning", "tensorflow"],
  "key_gaps": ["scikit-learn", "data visualization"]
}
```

## Configuration

Copy `backend/.env.example` to `backend/.env` and edit values. All variables have defaults — the system works out of the box.

| Variable | Default | Description |
|----------|---------|-------------|
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | SentenceTransformer model name |
| `CROSS_ENCODER_MODEL` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Cross-encoder for reranking |
| `LLM_MODEL` | `Qwen/Qwen2.5-1.5B-Instruct` | Local LLM (optional, ~3GB RAM) |
| `USE_LOCAL_LLM` | `false` | Enable local LLM for explanations |
| `TOP_K_RETRIEVE` | `100` | Candidates retrieved from FAISS |
| `TOP_K_RERANK` | `10` | Candidates returned after reranking |
| `FAISS_INDEX_PATH` | `data/processed/resumes.index` | FAISS index file |
| `DATABASE_PATH` | `data/processed/database.sqlite` | SQLite database |
| `LOG_LEVEL` | `info` | Python logging level |
| `RANDOM_SEED` | `42` | Reproducibility seed |
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `8000` | Server port |

## Dataset

The bundled sample includes 96 resumes across 27 job categories generated from templates. The `DatasetResolver` prefers, in order:
1. Hugging Face datasets (`sachinsenal/resume_dataset`) if `datasets` package is installed
2. Bundled CSV (`backend/data/sample/sample_resumes.csv`)

To regenerate the sample data:

```bash
uv run python3 scripts/generate_sample_data.py
```

## Testing

```bash
cd backend
uv run python3 -m pytest ../tests/ -v

# 79 tests covering all modules:
# - api, cleaner, config, database, dataset
# - encoder, index, loader, local_llm
# - metrics, ranker, retriever, template
```

Tests run against an in-memory SQLite database — no disk artifacts.

## Evaluation

```bash
docker compose run --rm backend python3 scripts/evaluate.py
```

Outputs a comparison table of raw FAISS vs. reranked metrics (P@K, R@K, MRR, NDCG) across all 27 job categories.

## Evaluation Metrics

Precision, recall, and ranking quality computed per category:

| Metric | Definition |
|--------|------------|
| **precision@k** | `|relevant ∩ top_k| / k` |
| **recall@k** | `|relevant ∩ top_k| / total_relevant` |
| **MRR** | Reciprocal rank of first relevant result |
| **NDCG@k** | Discounted cumulative gain (binary relevance) |

## Project Structure

```
backend/
  app/
    api/              # REST endpoints (health, search, rank, explain)
    data/             # Dataset loading, cleaning, generation
    embedding/        # TextEncoder + FAISSIndex
    evaluation/       # IR metric functions
    explanation/      # TemplateExplainer + LocalLLMExplainer
    models/           # Pydantic schemas + SQLite database
    reranking/        # CrossEncoderScorer + ResumeRanker
    retrieval/        # ResumeRetriever (encode → search → enrich)
    main.py           # FastAPI app factory with lifespan
  data/
    sample/           # Generated sample resumes CSV
    processed/        # Built index, embeddings, SQLite
    .env.example      # Documented config template
  pyproject.toml      # Project metadata + dependencies
  Dockerfile          # Multi-stage build
scripts/              # generate_sample_data, build_index, evaluate
tests/                # 13 test files, 79 tests
frontend/
  src/
    app/              # Next.js pages
    components/       # ResultCard, MatchScore, Explanation, SearchBar
    api/              # API client
  Dockerfile          # Node.js standalone build
docker-compose.yml    # Backend + frontend services
```

## Troubleshooting

| Problem | Cause | Fix |
|---------|-------|-----|
| `ModuleNotFoundError: No module named 'app'` | Running from wrong directory | `cd backend` before `uv run` |
| FAISS index not found on startup | First run or missing data | Runs auto-build; ensure sample CSV exists |
| `Port 8000 already in use` | Another uvicorn process | Kill it or change `PORT` in `.env` |
| Cross-encoder OOM | Low-memory environment | Model uses ~500MB; reduce batch in code if needed |
| LLM explanation empty | `use_local_llm=false` (default) | Set `USE_LOCAL_LLM=true` + restart |

## Transfer

```bash
# Archive and transfer to any machine with Docker
tar -czf talent-match.tar.gz Semantic-Talent-Match-Engine/

# On target machine
tar -xzf talent-match.tar.gz
cd Semantic-Talent-Match-Engine
docker compose build
docker compose up -d
# Open http://localhost:3000
```

## Technologies

- **Embedding**: sentence-transformers (all-MiniLM-L6-v2)
- **Vector Search**: FAISS (IndexFlatIP, brute-force cosine similarity)
- **Reranking**: Cross-Encoder (ms-marco-MiniLM-L-6-v2)
- **LLM**: Qwen2.5-1.5B-Instruct (optional, ~3GB RAM)
- **Backend**: FastAPI + uvicorn (Python ≥3.12)
- **Frontend**: Next.js 14 + Tailwind CSS
- **Storage**: SQLite (single connection, check_same_thread=False)
- **Deployment**: Docker + Docker Compose (multi-stage builds)

## License

MIT
