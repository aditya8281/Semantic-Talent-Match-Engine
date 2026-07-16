# Semantic Talent Match Engine

An AI-powered retrieval and ranking system that matches job descriptions with candidate resumes using semantic search, cross-encoder reranking, and explainable matching.

## Quick Start

```bash
docker compose build
docker compose up -d
```

Open http://localhost:3000, paste a job description, and search.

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

1. **Text Cleaning** — Resume fields (skills, education, experience) are cleaned and combined
2. **Embedding** — SentenceTransformer (`all-MiniLM-L6-v2`) converts resumes to 384-dim vectors
3. **Vector Search** — FAISS `IndexFlatIP` retrieves top-100 candidates via cosine similarity
4. **Reranking** — Cross-encoder (`ms-marco-MiniLM-L-6-v2`) scores each (JD, resume) pair for precision
5. **Explanation** — Template-based or LLM-generated explanation of match quality

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | System status, model loaded, index size |
| POST | `/search` | JD → ranked candidates |
| POST | `/rank` | Rerank specific resume IDs |
| POST | `/explain` | Generate match explanation |

## Dataset

By default, the system uses ~100 bundled sample resumes covering 27 job categories. For full-scale use, the DatasetResolver automatically loads from Hugging Face datasets or kagglehub when either library is available. The bundled sample is always the fallback.

## Evaluation

```bash
docker compose run --rm backend python scripts/evaluate.py
```

Outputs a comparison table of raw FAISS vs. reranked metrics (P@K, R@K, MRR, NDCG).

## Configuration

Set via environment variables in `docker-compose.yml` or `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `USE_LOCAL_LLM` | `false` | Enable local LLM for explanations |
| `LOG_LEVEL` | `info` | Python logging level |
| `RANDOM_SEED` | `42` | Reproducibility seed |

## Technologies

- **Embedding**: sentence-transformers (all-MiniLM-L6-v2)
- **Vector Search**: FAISS (IndexFlatIP)
- **Reranking**: Cross-Encoder (ms-marco-MiniLM-L-6-v2)
- **LLM**: Qwen2.5-1.5B-Instruct (optional, ~3GB RAM)
- **Backend**: FastAPI + uvicorn
- **Frontend**: Next.js 14 + Tailwind CSS
- **Storage**: SQLite
- **Deployment**: Docker + Docker Compose

## Project Structure

```
backend/app/           # Python backend modules
  api/                 # REST API endpoints
  data/                # Dataset loading and cleaning
  embedding/           # Text encoder + FAISS index
  retrieval/           # Candidate retrieval
  reranking/           # Cross-encoder reranking
  explanation/         # Template/LLM explanation
  evaluation/          # IR metrics
frontend/src/          # Next.js application
  components/          # UI components
  api/                 # API client
```

## Transfer

Copy the project directory to any machine with Docker:

```bash
tar -czf talent-match.tar.gz Semantic-Talent-Match-Engine/
# Transfer via USB, scp, or cloud
# On target machine:
tar -xzf talent-match.tar.gz
cd Semantic-Talent-Match-Engine
docker compose build
docker compose up -d
# Open http://localhost:3000
```

## License

MIT
