# Semantic Talent Match Engine

AI-powered resume-job matching with deep candidate understanding, explainable scoring, and adaptive evaluation across 7 analysis dimensions.

## Quick Start

```bash
docker compose build
docker compose up -d
```

Open [http://localhost:3000](http://localhost:3000). Upload PDF resumes at `/review` for detailed analysis.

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

First startup downloads the embedding model (~90MB) and builds a FAISS index.

## Features

### Analysis Pipeline (7 Phases)

| Phase | Feature | What It Does |
|-------|---------|-------------|
| 1 | **Candidate Persona** | Classifies candidate into role (ML Engineer, Backend, etc.) with confidence |
| 1 | **Intent Understanding** | Detects what the JD asks for (build, improve, deploy, research, maintain, evaluate) |
| 1 | **Tech Evolution** | Normalizes tech names via ontology (PyTorch → Deep Learning Framework) |
| 2 | **Skill Maturity** | Per-skill depth: beginner → expert with evidence from sections |
| 2 | **Project Importance** | 7-dimension project scoring (difficulty, scale, originality, business value, AI, production, impact) |
| 2 | **Contradiction Detection** | Flags unsupported claims, expertise mismatches, context gaps |
| 3 | **Score Explainability** | Per-judge breakdown showing what moved the composite score |
| 3 | **Resume Completeness** | Section coverage, content depth, quantification, action verbs |
| 3 | **Capability Inference** | Evidence-weighted capabilities from entities (project→1.0, skills→0.3) |
| 3 | **JD Profile Builder** | Expands JD skills into implicit expectations via ontology + KG |
| 3 | **Dual Views** | Recruiter View (match/gaps/red flags) vs Candidate View (strengths/growth) |
| 4 | **Adaptive Scoring** | Role-aware weights — research roles weight projects 30%, backend weights experience |
| 4 | **Evidence Graph** | Traceable inference chains: raw text → entity → score contribution |
| 4 | **Confidence Everywhere** | Every output carries a confidence score |
| 5 | **Recommendation Engine** | Missing skills, alternative roles, research areas with linked courses |
| 5 | **Self-Evaluation** | Cross-checks analysis consistency, flags contradictions, adjusts confidence |
| 6 | **GPT Benchmark** | Compare system output against GPT on test resume-JD pairs |
| 7 | **Knowledge Memory** | Persistent candidate profiles that accumulate across analyses |

### Core Pipeline

- **Semantic Search** — Hybrid FAISS (dense) + BM25+ (sparse) via RRF fusion
- **Cross-Encoder Reranking** — Pairwise relevance scoring with circuit breaker
- **5-Judge Composite** — Semantic, Skills, Experience, Education, Projects → weighted composite
- **Meta Judge** — Archetype-aware calibration (9 archetypes with confidence)
- **Skill Graph** — Ontology-based related-skill scoring (100+ typed nodes, 10 relationship types)
- **Explainable Scores** — Template-based or optional local LLM (Qwen2.5-1.5B)

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | System status, models loaded, index size, circuit breaker |
| POST | `/search` | Match JD against all indexed resumes |
| POST | `/rank` | Rerank specific resume IDs |
| POST | `/analyze` | Analyze one PDF resume against a JD (full pipeline) |
| POST | `/analyze/batch` | Analyze 1–50 PDF resumes |
| POST | `/explain` | Generate match explanation |
| GET | `/settings` | Runtime configuration (Ollama status, backend selection) |
| PUT | `/settings` | Update settings (persisted to JSON) |
| GET | `/v1/models` | OpenAI-compatible model listing (Ollama) |
| POST | `/v1/chat/completions` | OpenAI-compatible chat (proxied to Ollama) |

The `/analyze` response includes all phases: persona, intent, skill maturity, project scores, contradictions, completeness, score breakdown, adaptive weights, evidence graph, recommendations, self-evaluation, and confidence metadata.

## Tech Stack

| Layer | Technology |
|-------|------------|
| Search | FAISS (FlatIP), BM25+, RRF fusion |
| Embedding | SentenceTransformer `all-MiniLM-L6-v2` (384-dim) |
| Reranking | Cross-Encoder `ms-marco-MiniLM-L-6-v2` |
| LLM | Qwen2.5-1.5B-Instruct (optional, ~3GB) or Ollama models |
| Backend | FastAPI + uvicorn (Python ≥3.12) |
| Frontend | Next.js 14 + Tailwind CSS, settings page |
| Storage | SQLite, FAISS index, persistent candidate profiles |

## Project Structure

```
backend/app/
  analysis/      — Parsing, intent, skill maturity, projects, contradictions, completeness
  scoring/       — Adaptive weights, evidence graph, recommendations, self-evaluation
  explanation/   — Score breakdown, template explainer, local LLM explainer
  understanding/ — StructuredProfile, AIExtractor, CandidatePersona
  knowledge/     — Capability inference, JD profile builder (implicit expectations)
  memory/        — Persistent candidate knowledge store
  embedding/     — SentenceTransformer encoder, FAISS index
  retrieval/     — BM25+, hybrid retriever
  reranking/     — Cross-encoder scorer, ranker
  evaluation/    — Metrics, GPT benchmark
  api/           — FastAPI routes
frontend/src/
  components/    — React components (gauge, panels, badges, dual views)
  app/           — Next.js pages (search, review, health)
tests/           — 20+ test files, 150+ tests
scripts/         — Index builder, data generation, startup helpers
```

## Further Reading

See [ARCHITECTURE.md](ARCHITECTURE.md) for complete documentation: pipeline internals, module reference, scoring formulas, configuration, evaluation metrics, and design rationale.

## License

MIT
