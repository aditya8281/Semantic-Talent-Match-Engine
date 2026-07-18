# Semantic Talent Match Engine — CLAUDE.md

## Project Overview
AI-powered resume-job matching with deep candidate understanding, explainable scoring, and adaptive evaluation. Backend: FastAPI + Python ≥3.12. Frontend: Next.js 14 + Tailwind CSS.

## Backend Conventions
- **Package manager**: `uv` (not pip/conda). Run `uv sync` to install, `uv run python3 -m pytest` to test.
- **Python style**: ruff with select = E, F, I, N, W. Line length 100. Type hints preferred.
- **Test framework**: pytest. 150+ tests across 19 files in `tests/`. Config in `backend/pyproject.toml`.
- **Dependency injection via globals**: models (encoder, cross-encoder) initialized once in `main.py` lifespan, injected into routers via `init_*()` functions.
- **Error handling**: each analysis module wraps in try/except so one module failure doesn't block the pipeline.

## Key Architecture
- **analysis/**: NLP modules (parser, intent, skill maturity, contradictions, completeness, knowledge graph, ontology)
- **understanding/**: StructuredProfile, AIExtractor (LLM-based), HiringIntent schemas
- **knowledge/**: Capability inference (evidence-weighted), JD profile builder (implicit expectations)
- **judges/**: 5-judge scoring (semantic, skills, experience, education, projects) + meta-judge
- **scoring/**: Adaptive weights, evidence graph, recommendations, self-evaluation
- **api/analyze.py**: Orchestrates all 7 analysis phases, response dict with 20+ keys
- **api/settings.py**: Runtime config API + Ollama client (host discovery, model list/pull/use)
- **api/openai_proxy.py**: OpenAI-compatible /v1/* endpoints (models, chat) proxied to Ollama
- **embedding/**: SentenceTransformer (384-dim), FAISS index (HNSW default)
- **retrieval/**: BM25+ sparse + FAISS dense → RRF fusion hybrid search
- **reranking/**: Cross-encoder with batched circuit breaker

## Settings & LLM Management
- **Runtime settings** persist to `data/settings.json`, override startup config at runtime
- **Three-tier explanation fallback**: Ollama → Transformers (lazy-init) → Template
- **Ollama discovery**: tries `OLLAMA_HOST` env var, then `localhost`, `host.docker.internal`, `172.17.0.1`
- **Lazy LLM init**: `LocalLLMExplainer` created on first `/explain` request if runtime settings enable it, even when startup config had `USE_LOCAL_LLM=false`
- **Settings page** at `/settings` (frontend): General tab (read-only config) + LLM tab (model list, pull, activate)

## Frontend Conventions
- **TypeScript**: strict mode, `tsc --noEmit` for type checking
- **API client**: `src/api/client.ts` — centralized fetch wrappers with timeout + abort signal composition
- **Component pattern**: functional with `useCallback` for handlers, `useRef` for abort controllers
- **API proxy**: Next.js rewrites `/api/*` → backend — no CORS
- **Design system**: OKLCH colors, system UI font stack, SVG icons (no icon library)
- **Color tokens**: `ink` (gray, hue 260), `silk` (warm red, hue 25), semantic match colors

## Testing
- `cd backend && uv run python3 -m pytest ../tests/ -v`
- `cd backend && uv run python3 -m pytest ../tests/ -v --cov=app`
- In-memory SQLite for DB tests — no disk artifacts

## Common Tasks
- **Add new analysis module**: Create in `analysis/` or `knowledge/`, import in `api/analyze.py`, add try/except, add to response dict
- **Add frontend field**: Update `AnalyzeResponse` / `BatchResultItem` in `src/api/client.ts`, add prop to `ReviewResult.tsx`, wire in `review/page.tsx`
- **Run backend**: `cd backend && uv run uvicorn app.main:app --reload --port 8000`
- **Run frontend**: `cd frontend && npm run dev`
