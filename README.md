# Semantic Talent Match Engine

AI-powered retrieval and ranking system matching job descriptions with candidate resumes using semantic search, cross-encoder reranking, structured resume parsing, skill-graph ontology, and explainable matching.

## Quick Start

```bash
docker compose build
docker compose up -d
```

Open http://localhost:3000 to search for candidates, or navigate to `/review` to upload resumes (PDF) and get personal compatibility analysis.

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

**Two features:**
- **Search** (`/`) — Paste a JD to find the best matching candidates from the indexed resume pool
- **Review** (`/review`) — Upload 1–50 PDF resumes against a JD for detailed compatibility, skill gaps, and suggestions

## Architecture

```
┌─────────────────┐     ┌───────────────────────────────────────┐
│   Frontend       │     │    Backend                            │
│   Next.js 14     │────▶│   FastAPI                             │
│   Port 3000      │     │   Port 8000                           │
└─────────────────┘     └──────────┬────────────────────────────┘
                                   │
                      ┌────────────┴────────────────┐
                      │   ML Pipeline (in-process)    │
                      │  ┌──────┐ ┌──────────┐       │
                      │  │FAISS │ │BM25+     │       │
                      │  │Index │ │Index     │       │
                      │  └──┬───┘ └────┬─────┘       │
                      │     └────┬─────┘              │
                      │     RRF Fusion                │
                      │  ┌──────────────────────┐     │
                      │  │ JD Intent Analyzer    │     │
                      │  │ → category (20 types) │     │
                      │  │ → seniority level     │     │
                      │  │ → required/preferred  │     │
                      │  │   skill splitting     │     │
                      │  └──────────┬───────────┘     │
                      │  ┌──────────┴───────────┐     │
                      │  │ Cross-Encoder +       │     │
                      │  │ Composite Scoring     │     │
                      │  │ → CE (0.40)           │     │
                      │  │ → skill 2×req (0.25)  │     │
                      │  │ → category (0.15)     │     │
                      │  │ → experience (0.10)   │     │
                      │  │ → seniority (0.10)    │     │
                      │  └──────────────────────┘     │
                      │  ┌──────┐ ┌──────────┐       │
                      │  │SQLite│ │(Optional)│       │
                      │  │      │ │Local LLM │       │
                      │  └──────┘ └──────────┘       │
                      │  ┌─────────────────────┐     │
                      │  │ Section Chunker      │     │
                      │  │ → weighted sections  │     │
                      │  │ → fallback for       │     │
                      │  │   unstructured text  │     │
                      │  └─────────────────────┘     │
                      │  ┌────────────────────┐      │
                      │  │ Resume Parser       │      │
                      │  │ → sections          │      │
                      │  │ → experience years  │      │
                      │  │ → education level   │      │
                      │  └────────────────────┘      │
                      │  ┌────────────────────┐      │
                      │  │ Skill Graph (30+)   │      │
                      │  │ → related matches   │      │
                      │  │ → partial scoring   │      │
                      │  └────────────────────┘      │
                      └─────────────────────────────┘
```

## Pipeline

1. **Text Cleaning** — Resume fields (skills, education, experience) cleaned and combined
2. **JD Intent Analysis** — Classify JD into 20 categories, extract seniority level, required/preferred skills
3. **Section Chunking** — Split resumes into weighted sections for targeted retrieval
4. **Embedding** — SentenceTransformer (`all-MiniLM-L6-v2`) converts resumes to 384-dim vectors
5. **Vector Search** — FAISS `IndexFlatIP` retrieves top-100 candidates via cosine similarity
6. **Sparse Search** — BM25+ indexes resumes; hybrid retrieval via Reciprocal Rank Fusion (RRF, k=60)
7. **Reranking** — Cross-encoder (`ms-marco-MiniLM-L-6-v2`) scores each (JD, resume) pair
8. **Skill Matching** — Skill ontology graph gives partial credit for related skills (e.g., Python→Django)
9. **Resume Parsing** — Structure extraction: sections, experience years, education level
10. **Enhanced Composite Scoring** — `40% CE + 25% skill (req 2× pref) + 15% category + 10% experience + 10% seniority`
11. **Explanation** — Template-based or LLM-generated explanation of match quality

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | System status, model loaded, index size |
| POST | `/search` | Match a JD against all indexed resumes (composite score) |
| POST | `/rank` | Rerank a specific set of resume IDs |
| POST | `/explain` | Generate a match explanation for one resume |
| POST | `/analyze` | Analyze a single PDF resume against a JD |
| POST | `/analyze/batch` | Analyze 1–50 PDF resumes against a JD (batch) |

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

// Response 200 — top 10 ranked candidates (composite score)
{
  "results": [
    {
      "resume_id": "res_042",
      "score": 0.87,
      "rank": 1,
      "category": "DATA SCIENCE",
      "skills": "Python, Machine Learning, SQL, TensorFlow",
      "education": "MS in Computer Science",
      "experience": "5 years building ML models at a fintech startup",
      "experience_years": 5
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

### POST /analyze

Upload a single PDF resume with a job description. Returns compatibility score, skill gap analysis, structured resume data, and improvement suggestions.

```
// Request — multipart/form-data
// resume: <PDF file>
// job_description: string
```

```json
// Response 200
{
  "score": 0.72,
  "matched_skills": ["python", "sql"],
  "related_skills": ["django"],
  "gaps": ["kubernetes"],
  "suggestions": [
    "Add a kubernetes experience to your resume...",
    "Your resume shows related experience in django..."
  ],
  "explanation": "Resume shows strong alignment...",
  "experience_years": 5.0,
  "education_level": "masters",
  "has_degree": true
}
```

### POST /analyze/batch

Same as `/analyze` but accepts multiple PDF files. Processes independently — one bad PDF doesn't kill the batch.

```
// Request — multipart/form-data
// resumes: <PDF files[]> (max 50)
// job_description: string
```

```json
// Response 200
{
  "results": [
    {
      "filename": "resume1.pdf",
      "rank": 1,
      "score": 0.85,
      "matched_skills": [...],
      "related_skills": [...],
      "gaps": [...],
      "suggestions": [...],
      "explanation": "...",
      "experience_years": 7.0,
      "education_level": "phd",
      "has_degree": true
    }
  ],
  "errors": [
    { "filename": "corrupt.pdf", "error": "Could not read PDF file" }
  ],
  "total": 4,
  "failed": 1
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
| `CORS_ORIGINS` | `*` | Comma-separated allowed origins |

## Dataset

The bundled sample includes ~100 resumes across 27 job categories generated from templates. The `DatasetResolver` prefers, in order:
1. Hugging Face datasets (`sachinsenal/resume_dataset`) if `datasets` package is installed
2. Bundled CSV (`backend/data/sample/sample_resumes.csv`)

To regenerate the sample data:

```bash
uv run python3 ../scripts/generate_sample_data.py
```

## Testing

```bash
cd backend
uv run python3 -m pytest ../tests/ -v

# 182 tests covering all modules:
# - api, cleaner, config, database, dataset
# - encoder, index, loader, local_llm
# - metrics, parser, ranker, retriever
# - skill_graph, skill_matcher, template
# - bm25, jd_analyzer, chunker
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
    analysis/         # Resume parsing, skill graph, JD intent, chunking
      parser.py       # Section splitting, experience years, education
      skill_graph.py  # 40+ skill clusters with bidirectional relations
      skill_matcher.py# Keyword matcher + graph-integrated scoring
      pdf_extractor.py# pypdf text extraction
      jd_analyzer.py  # JD intent: 20 category signatures, seniority, skill split
      chunker.py      # Weighted section chunking for targeted retrieval
    api/              # REST endpoints (health, search, rank, explain, analyze)
    data/             # Dataset loading, cleaning, generation
    embedding/        # TextEncoder + FAISSIndex
    evaluation/       # IR metric functions
    explanation/      # TemplateExplainer + LocalLLMExplainer
    models/           # Pydantic schemas + SQLite database
    reranking/        # CrossEncoderScorer + ResumeRanker (composite scoring)
    retrieval/        # ResumeRetriever + BM25+ sparse index
      retriever.py    # Dense → BM25 hybrid via RRF fusion
      bm25.py         # BM25+ with k1/b/delta tuning, pre-tokenized
    main.py           # FastAPI app factory with lifespan
  data/
    sample/           # Generated sample resumes CSV
    processed/        # Built index, embeddings, SQLite
    .env.example      # Documented config template
  pyproject.toml      # Project metadata + dependencies
  Dockerfile          # Multi-stage build
scripts/              # generate_sample_data, build_index, evaluate
tests/                # 19 test files, 182 tests
frontend/
  src/
    app/              # Next.js pages (/ and /review)
    components/       # ResultCard, MatchScore, Explanation, SearchBar,
                      # ResumeUpload, ReviewResult, BatchResultList,
                      # SkillMatchPanel, CompatibilityGauge, SuggestionList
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
