# Architecture

> **System design, pipeline internals, and module reference for the Semantic Talent Match Engine.**

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Search Pipeline](#2-search-pipeline)
3. [Analyze Pipeline](#3-analyze-pipeline)
4. [Module Reference](#4-module-reference)
   - [4.1 Embedding & FAISS Index](#41-embedding--faiss-index)
   - [4.2 BM25+ Sparse Index](#42-bm25-sparse-index)
   - [4.3 Hybrid Retrieval & RRF Fusion](#43-hybrid-retrieval--rrf-fusion)
   - [4.4 JD Intent Analyzer](#44-jd-intent-analyzer)
   - [4.5 Cross-Encoder Scorer](#45-cross-encoder-scorer)
   - [4.6 Batched Cross-Encoder & Circuit Breaker](#46-batched-cross-encoder--circuit-breaker)
   - [4.7 Resume Ranker & Composite Scoring](#47-resume-ranker--composite-scoring)
   - [4.8 Skill Extraction & Matching](#48-skill-extraction--matching)
   - [4.9 Resume Parser](#49-resume-parser)
   - [4.10 Section Chunker](#410-section-chunker)
   - [4.11 Explanations: Template & LLM](#411-explanations-template--llm)
   - [4.12 Skill Graph Ontology](#412-skill-graph-ontology)
   - [4.13 Candidate Persona & Intent Understanding](#413-candidate-persona--intent-understanding)
   - [4.14 Skill Maturity Analyzer](#414-skill-maturity-analyzer)
   - [4.15 Project Importance Scorer](#415-project-importance-scorer)
   - [4.16 Contradiction Detector](#416-contradiction-detector)
   - [4.17 Resume Completeness Scorer](#417-resume-completeness-scorer)
   - [4.18 Score Breakdown Explainer](#418-score-breakdown-explainer)
   - [4.19 Adaptive Scoring](#419-adaptive-scoring)
   - [4.20 Evidence Graph](#420-evidence-graph)
   - [4.21 Recommendation Engine](#421-recommendation-engine)
   - [4.22 Self-Evaluation](#422-self-evaluation)
   - [4.23 Benchmark Harness](#423-benchmark-harness)
   - [4.24 Candidate Profile Store](#424-candidate-profile-store)
   - [4.25 Capability Inferrer](#425-capability-inferrer)
   - [4.26 JD Profile Builder](#426-jd-profile-builder)
5. [API Reference](#5-api-reference)
6. [Configuration Reference](#6-configuration-reference)
7. [Frontend Architecture](#7-frontend-architecture)
8. [Dataset & Data Flow](#8-dataset--data-flow)
9. [Testing](#9-testing)
10. [Evaluation](#10-evaluation)

---

## 1. System Overview

```
┌────────────────────────────────────────────────────────────────────┐
│  Frontend: Next.js 14 + Tailwind CSS                               │
│  Port 3000 · Next.js rewrites /api/* → backend                     │
│  Pages: / (search), /review (analyze), /health (status)            │
└──────────────────────────┬─────────────────────────────────────────┘
                           │  /api/* (proxied, no CORS needed)
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│  Backend: FastAPI + uvicorn · Port 8000                             │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  REST Endpoints                                              │   │
│  │  POST /search  GET /health  POST /rank                      │   │
│  │  POST /analyze  POST /analyze/batch  POST /explain          │   │
│  │  ┌──────────────────────────────────┐                        │   │
│  │  │  Rate Limiter (100 req/min per IP)│                       │   │
│  │  └──────────────────────────────────┘                        │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                           │                                         │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  ML Pipeline (in-process, same Python process)               │   │
│  │                                                              │   │
│  │  ┌──────────────┐    ┌──────────────┐                        │   │
│  │  │  TextEncoder │    │  BM25+ Index │                        │   │
│  │  │  (384-dim)   │    │  (sparse)    │                        │   │
│  │  └──────┬───────┘    └──────┬───────┘                        │   │
│  │         │                   │                                 │   │
│  │  ┌──────┴───────────────────┴───────┐                         │   │
│  │  │  ResumeRetriever                  │                         │   │
│  │  │  Hybrid search via RRF fusion    │                         │   │
│  │  └──────────────┬──────────────────┘                          │   │
│  │                 │                                              │   │
│  │  ┌──────────────┴──────────────────┐                          │   │
│  │  │  JDAnalyzer                     │                          │   │
│  │  │  → category classification      │                          │   │
│  │  │  → seniority detection          │                          │   │
│  │  │  → required/preferred skill     │                          │   │
│  │  │    splitting                    │                          │   │
│  │  └──────────────┬──────────────────┘                          │   │
│  │                 │                                              │   │
│  │  ┌──────────────┴──────────────────┐                          │   │
│  │  │  ResumeRanker                   │                          │   │
│  │  │  Composite scoring:             │                          │   │
│  │  │  CE(0.40) + Skill(0.25)        │                          │   │
│  │  │  + Category(0.15) + Exp(0.10)  │                          │   │
│  │  │  + Seniority(0.10)             │                          │   │
│  │  └──────────────┬──────────────────┘                          │   │
│  │                 │                                              │   │
│  │  ┌──────────────┴──────────────────┐                          │   │
│  │  │  Skill extraction & matching    │                          │   │
│  │  │  + Skill graph (related, 0.7×) │                          │   │
│  │  └─────────────────────────────────┘                          │   │
│  │                                                              │   │
│  │  ┌──────────────┐    ┌──────────────┐                        │   │
│  │  │  TextCleaner │    │ ResumeParser │                        │   │
│  │  └──────────────┘    └──────────────┘                        │   │
│  │                                                              │   │
│  │  ┌──────────────┐    ┌──────────────────────┐                │   │
│  │  │  Section     │    │  Explanation          │                │   │
│  │  │  Chunker     │    │  Template or LLM      │                │   │
│  │  └──────────────┘    └──────────────────────┘                │   │
│  │                                                              │   │
│  │  ┌──────────────────────────────────────────┐                │   │
│  │  │  BatchedCEScorer (thread-safe, circuit   │                │   │
│  │  │  breaker, backpressure, timeout)         │                │   │
│  │  └──────────────────────────────────────────┘                │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                           │                                         │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Storage                                                    │   │
│  │  ┌──────────────────┐  ┌──────────────────┐                 │   │
│  │  │  SQLite (resumes, │  │  FAISS index      │                │   │
│  │  │  JDs, metadata)   │  │  (HNSW/FlatIP)    │               │   │
│  │  └──────────────────┘  └──────────────────┘                 │   │
│  │  ┌──────────────────┐  ┌──────────────────┐                 │   │
│  │  │  BM25 index (in-  │  │  .npy/.pkl cached │               │   │
│  │  │  memory, inverted  │  │  embeddings       │               │   │
│  │  │  index)            │  │                   │                │   │
│  │  └──────────────────┘  └──────────────────┘                 │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

### Component Roles

| Component | Role |
|-----------|------|
| **TextEncoder** | SentenceTransformer (`all-MiniLM-L6-v2`) → 384-dim L2-normalized embeddings. Single-query LRU cache. |
| **FAISSIndex** | Vector index (configurable: HNSW, FlatIP, IVFFlat). Holds all resume embeddings. |
| **BM25+** | Pure-Python sparse retriever. Inverted index. Tunable k1, b, delta parameters. |
| **ResumeRetriever** | Orchestrates dense + sparse search. RRF fusion. Optionally merges section-chunk results. Enriches with SQLite metadata. |
| **JDAnalyzer** | Classifies JD into 20 job categories, extracts seniority level, experience years, splits skills into required/preferred. |
| **ResumeRanker** | Composite scoring over retrieved candidates. Weighted combination of cross-encoder, skill match, category alignment, experience, seniority. |
| **CrossEncoderScorer** | `ms-marco-MiniLM-L-6-v2` pairwise relevance scorer. |
| **BatchedCEScorer** | Thread-safe wrapper with backpressure, timeout, and circuit breaker. Accumulates requests from concurrent callers into batched predict() calls. |
| **SkillMatcher** | Extracts skills from text via regex against a hand-crafted taxonomy (~180 skills). Matches via exact string. Integration with skill graph for related-skill scoring. |
| **SkillGraph** | Ontology mapping ~40 skill clusters with bidirectional relations. "Python" ↔ ["Django", "Flask", "pandas", ...]. |
| **ResumeParser** | Extracts structured sections from resume text: experience, education, skills, certifications, projects. Infers experience years and education level. |
| **SectionChunker** | Splits resume text into weighted sections (experience 0.40, skills 0.30, etc.) for multi-vector retrieval. |
| **TemplateExplainer** | Generates match explanations using category-keyword templates — no LLM needed. |
| **LocalLLMExplainer** | Lazy-loaded Qwen2.5-1.5B-Instruct for richer, context-aware explanations. |
| **RateLimiterMiddleware** | Sliding-window rate limiter: 100 req/min per IP. Bypasses health endpoint. |
| **TextCleaner** | Normalizes text: lowercasing, whitespace collapsing, special character removal. |
| **CandidatePersona** | Classifies candidate into 9 role archetypes with confidence via keyword signals. |
| **IntentAnalyzer** | Detects JD ask type from 6 intents (build, improve, deploy, research, maintain, evaluate). |
| **SkillMaturityAnalyzer** | Per-skill depth assessment (beginner→expert) with section evidence. |
| **ProjectScorer** | 7-dimension project importance scoring (difficulty, scale, originality, etc.). |
| **ContradictionDetector** | Flags unsupported claims, expertise mismatches, and context gaps. |
| **CompletenessScorer** | 5-dimension resume completeness (coverage, depth, contact, quantification, verbs). |
| **ScoreBreakdown** | Per-judge breakdown of composite score with reasoning and key drivers. |
| **AdaptiveScoring** | Role-aware weight profiles across 12 roles, adjusted by intent. |
| **EvidenceGraph** | Traceable inference tree from raw text → entity → score contribution. |
| **RecommendationEngine** | Generates skill courses, alternative roles, and research area suggestions. |
| **SelfEvaluation** | 4 consistency checks producing quality score + confidence adjustment. |
| **GPTBenchmark** | Compares system vs GPT-4o-mini on standardized test cases. |
| **ProfileStore** | Persistent candidate memory via SQLite (SHA-256 fingerprint, cross-session). |

---

## 2. Search Pipeline

The search flow (`POST /search`) connects the two main sub-pipelines: retrieval and ranking.

### Flow

```
User submits JD text (min 10 chars, max 5000 chars)
        │
        ▼
┌──────────────────┐
│  1. JDAnalyzer   │ ←─── analyzes JD in full before retrieval
│     analyzes JD  │
│     - category   │      Returns: target_category, seniority,
│     - seniority  │      required_years, required_skills,
│     - skills     │      preferred_skills, query_context
│     - experience │
└────────┬─────────┘
         │ enriched query + signals
         ▼
┌──────────────────┐
│  2. TextEncoder  │ ←─── encodes enriched query to 384-dim vector
│     encode_query │      Uses LRU cache for repeated JDs
└────────┬─────────┘
         │ query vector (1, 384)
         ▼
┌──────────────────┐     ┌──────────────────┐
│  3a. FAISS search│     │  3b. BM25 search │ ←─── parallel if hybrid enabled
│     (dense)      │     │     (sparse)      │
│     top_k × 2    │     │     top_k × 2    │
└────────┬─────────┘     └────────┬──────────┘
         │                        │
         └───────────┬────────────┘
                     │
                     ▼
         ┌──────────────────────┐
         │  4. RRF Fusion       │ ←─── Reciprocal Rank Fusion
         │   dense + sparse     │      score = Σ 1/(k + rankᵢ)
         │   top_k × 2          │      k=60 (configurable)
         └──────────┬───────────┘
                    │ fused list of (resume_id, score)
                    ▼
         ┌──────────────────────┐
         │  5. Optional:        │ ←─── section-aware search if
         │   Section merge      │      section_index is configured
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │  6. Enrich with      │ ←─── SQLite: skills, education,
         │   SQLite metadata    │      experience, category, etc.
         └──────────┬───────────┘
                    │ enriched candidate list (top 100)
                    ▼
         ┌──────────────────────┐
         │  7. ResumeRanker     │ ←─── full composite scoring
         │   rerank(top_k=10)   │
         │   - Cross-encoder    │      Each candidate scored:
         │   - Skill match      │      score = 0.40·CE + 0.25·skill
         │   - Category         │      + 0.15·category + 0.10·exp
         │   - Experience       │      + 0.10·seniority
         │   - Seniority        │
         └──────────┬───────────┘
                    │ ranked candidates (top 10)
                    ▼
         ┌──────────────────────┐
         │  8. Response         │
         │  → rank + score +    │
         │    metadata to user  │
         └──────────────────────┘
```

### Scoring Weights

When the cross-encoder is healthy:
- Cross-encoder similarity: **0.40**
- Skill match (required 2× weight of preferred): **0.25**
- Category alignment: **0.15**
- Experience years vs JD requirement: **0.10**
- Seniority level match: **0.10**

When the cross-encoder circuit breaker is open (all CE scores near zero), weights redistribute:
- Skill match: **0.35**
- Category alignment: **0.25**
- Experience: **0.20**
- Seniority: **0.20**

### Skill Score Detail

The skill_composite component (0.25 weight) is computed as:

```
required_ratio = matched_required / total_required
preferred_ratio = matched_preferred / total_preferred
skill_composite = 0.67 × required_ratio + 0.33 × preferred_ratio
```

Required skills are weighted 2× preferred skills within the skill component.

---

## 3. Analyze Pipeline

The analyze endpoints (`POST /analyze`, `POST /analyze/batch`) run a single-resume analysis that returns detailed skill gaps, suggestions, and structured resume data.

### Flow

The analyze pipeline runs a single resume through 7 analysis phases, each building on the previous. The pipeline diagram below shows the complete flow — older features at the top, newer phases below.

```
Upload PDF resume(s) + JD text
        │
        ▼
╔═══════════════════════════════════════════════════╗
║   PHASE 1 — Foundation (extraction + encoding)   ║
╚═══════════════════════════════════════════════════╝
        │
        ▼
┌──────────────────┐
│  1. PDF Extract  │ ←─── pypdf text extraction from PDF bytes
│     + Validate   │      10 MB limit, min 20 chars, PDF only
└────────┬─────────┘
         │ raw text
         ▼
┌──────────────────┐
│  2. TextCleaner  │ ←─── normalize: collapse whitespace,
│     normalize    │      lowercase, strip special chars
└────────┬─────────┘
         │ cleaned text
         ▼
┌──────────────────┐     ┌──────────────────┐
│  3a. TextEncoder │     │  3b. TextEncoder │ ←─── encode both to
│     resume → emb │     │     JD → emb      │      384-dim vectors
└────────┬─────────┘     └────────┬──────────┘
         └───────────┬────────────┘
                     ▼
         ┌──────────────────────────────────────────┐
         │  4. JDAnalyzer                            │
         │     category, seniority, skills, intent   │
         └──────────────────┬───────────────────────┘
                            │ intent (build/deploy/research/...)
                            ▼
         ┌──────────────────────────────────────────┐
         │  5. CandidatePersona                      │
         │     role classification with confidence   │
         └──────────────────┬───────────────────────┘
                            │ persona + confidence
                            ▼
         ┌──────────────────────────────────────────┐
         │  6. Cosine Similarity + Cross-encoder     │
         │     resume·JD embedding dot product (0.30)│
         │     + CE pairwise scoring (0.50)          │
         └──────────────────┬───────────────────────┘
                            │ semantic scores
                            ▼
         ┌──────────────────────────────────────────┐
         │  7. SkillMatcher + SkillGraph             │
         │     exact match + related (0.7×) credit   │
         └──────────────────┬───────────────────────┘
                            │ matched, gaps, related
                            ▼
         ┌──────────────────────────────────────────┐
         │  8. ResumeParser                          │
         │     sections, experience_years, education  │
         └──────────────────────────────────────────┘
                            │
                            ▼
╔═══════════════════════════════════════════════════╗
║   PHASE 2 — Deep Understanding                   ║
╚═══════════════════════════════════════════════════╝
                            │
         ┌──────────────────────────────────────────┐
         │  9. Skill Maturity — per-skill depth     │
         │     beginner→expert with evidence        │
         └──────────────────┬───────────────────────┘
                            │
         ┌──────────────────────────────────────────┐
         │ 10. Project Importance — 7-dimension     │
         │     scoring (difficulty, scale, etc.)    │
         └──────────────────┬───────────────────────┘
                            │
         ┌──────────────────────────────────────────┐
         │ 11. Contradiction Detection               │
         │     flags unsupported claims, mismatches  │
         └──────────────────────────────────────────┘
                            │
                            ▼
╔═══════════════════════════════════════════════════╗
║   PHASE 3 — Explainability + Completeness        ║
╚═══════════════════════════════════════════════════╝
                            │
         ┌──────────────────────────────────────────┐
         │ 12. Score Breakdown — per-judge weights  │
         │     with reasoning + key drivers         │
         └──────────────────┬───────────────────────┘
                            │
         ┌──────────────────────────────────────────┐
         │ 13. Resume Completeness — 5-dimension    │
         │     (coverage, depth, contact, etc.)     │
         └──────────────────────────────────────────┘
                            │
                            ▼
╔═══════════════════════════════════════════════════╗
║   PHASE 4 — Adaptive Scoring + Evidence          ║
╚═══════════════════════════════════════════════════╝
                            │
         ┌──────────────────────────────────────────┐
         │ 14. Adaptive Scoring — role-aware weights│
         │     12 profiles, intent modifiers        │
         └──────────────────┬───────────────────────┘
                            │
         ┌──────────────────────────────────────────┐
         │ 15. Evidence Graph — inference chains    │
         │     raw text → entity → score            │
         └──────────────────────────────────────────┘
                            │
                            ▼
╔═══════════════════════════════════════════════════╗
║   PHASE 5 — Recommendations + Self-Evaluation    ║
╚═══════════════════════════════════════════════════╝
                            │
         ┌──────────────────────────────────────────┐
         │ 16. Recommendation Engine                 │
         │     skill courses, alt roles, research   │
         └──────────────────┬───────────────────────┘
                            │
         ┌──────────────────────────────────────────┐
         │ 17. Self-Evaluation — 4 consistency      │
         │     checks, confidence adjustment        │
         └──────────────────────────────────────────┘
                            │
                            ▼
╔═══════════════════════════════════════════════════╗
║   PHASE 6 — GPT Benchmark (analysis mode only)   ║
║   Compares system output vs GPT-4o-mini on       ║
║   5 default test cases (invoked separately)       ║
╚═══════════════════════════════════════════════════╝
                            │
                            ▼
╔═══════════════════════════════════════════════════╗
║   PHASE 7 — Knowledge Memory                      ║
║   Persistent candidate profiles via ProfileStore  ║
║   (SHA-256 fingerprint, SQLite persistence,       ║
║    cross-analysis skill history)                  ║
╚═══════════════════════════════════════════════════╝
                            │
                            ▼
         ┌──────────────────────────────────────────┐
         │ 18. Response                              │
         │ composite_score, matched_skills, gaps,    │
         │ skill_maturity, project_importance,       │
         │ contradictions, completeness,             │
         │ score_breakdown, adaptive_scoring,        │
         │ evidence_graph, recommendations,          │
         │ evaluation, confidence, memory            │
         └──────────────────────────────────────────┘
```

### Analyze Composite Score

The base composite (Phase 1) feeds into adaptive scoring (Phase 4):

```
base_score = 0.50 × CE_score + 0.30 × cosine_sim + 0.20 × skill_ratio

adaptive_score = Σ(w_judge × judge_score) for each of 5 judges,
  where w_judge comes from role-aware weight profiles
  and judges are: semantic, skills, experience, education, projects
```

- **CE_score**: Cross-encoder relevance (base weight 0.50)
- **cosine_sim**: Embedding cosine similarity (base weight 0.30)
- **skill_ratio**: Skill match ratio with graph-related credit (base weight 0.20)

**5-Judge Composite (post Phase 4):**
- **Semantic Judge**: cross-encoder + cosine similarity scores
- **Skills Judge**: exact skill match + graph-related skill credit
- **Experience Judge**: experience years alignment with JD requirements
- **Education Judge**: education level match (PhD→research, etc.)
- **Projects Judge**: project importance scorers

Adaptive role profiles reweight these 5 judges. For example, a research scientist role assigns 30% to projects and 15% to education, while a backend developer role assigns 25% to experience and 5% to education.

### Batch Processing

- Accepts 1–50 PDF uploads per request
- Each file processed independently in sequence
- One failed file doesn't affect others
- Results sorted by score descending with computed ranks
- Structure: `{ results: [...items], errors: [...errors], total: N, failed: N }`

---

## 4. Module Reference

### 4.1 Embedding & FAISS Index

**Files:** `backend/app/embedding/encoder.py`, `backend/app/embedding/index.py`

**TextEncoder** wraps `SentenceTransformer` for text-to-embedding conversion:
- Model: `all-MiniLM-L6-v2` (384-dim output)
- L2-normalized embeddings (cosine similarity = dot product)
- LRU query cache (128 entries) for repeated JD texts
- Loads on `cuda` if available, else `cpu`
- Single encode `encode_query()` method returns `(1, 384)` ndarray
- Batch `encode()` method for index build

**FAISSIndex** wraps a FAISS vector index:
- Index type configurable: `FlatIP` (brute-force), `IVFFlat` (k-means), `HNSW` (graph)
- Default: `HNSW` with M=32
- Faiss `IndexIDMap` for direct ID-based search results
- `search()` returns `list[tuple[id_str, score]]`
- `build()` + `save()` / `load()` with separate `.index` and `.pkl` files
- Supports optional memory-mapping (`use_mmap`)

```python
encoder.encode(["resume text"])  # → ndarray (1, 384)
index.search(query_vec, top_k=100)  # → [("res_001", 0.92), ...]
```

---

### 4.2 BM25+ Sparse Index

**Files:** `backend/app/retrieval/bm25.py`, `backend/app/retrieval/retriever.py`

A pure-Python BM25+ implementation with:
- Tunable BM25 parameters: `k1` (term saturation, default 1.5), `b` (length normalization, default 0.75), `delta` (BM25+ relevance boost, default 0.5)
- Inverted index structure: `term → [(doc_id, term_freq_in_doc), ...]`
- Pre-tokenized with word-boundary regex and stopword filtering
- `search()` collects candidates from inverted index, computes BM25+ scores, returns top-K

The BM25+ formula extends BM25 with an additive delta term to prevent bias against longer documents:

```
BM25(t, d) = IDF(t) × [TF(t, d) × (k1 + 1)] / [TF(t, d) + k1 × (1 - b + b × |d| / avgdl)] + δ
```

---

### 4.3 Hybrid Retrieval & RRF Fusion

**File:** `backend/app/retrieval/retriever.py`

The `ResumeRetriever` orchestrates multi-strategy retrieval:

1. Runs JD analysis first (category classification, seniority, skill extraction)
2. Constructs an enriched query by prepending the category signal: `"DATA SCIENTIST role. {original JD}"`
3. Embeds enriched query and searches FAISS (top_k × 2, default 200)
4. If hybrid mode and BM25 is built, also runs BM25 search (top_k × 2)
5. Fuses results via **Reciprocal Rank Fusion (RRF)**:

```
RRF_score(doc) = Σ 1 / (k + rank_i(doc))
  where k = 60 (rrf_k parameter)
  and rank_i is the position in each result list
```

6. Optionally merges section-aware results via RRF (if section_index configured)
7. Enriches results with SQLite metadata (skills, education, experience, category, cleaned_text)
8. Attaches JD analysis signals to each candidate for the ranker

---

### 4.4 JD Intent Analyzer

**File:** `backend/app/analysis/jd_analyzer.py`

Extracts structured signals from job descriptions before retrieval:

**Category Classification** — matches JD text against 20 category keyword signatures:

| Category | Keywords |
|----------|----------|
| DATA SCIENCE | data scientist, data science, machine learning, statistical modeling |
| MACHINE LEARNING ENGINEER | ml engineer, machine learning engineer, mlops, model deployment |
| DATA ANALYST | data analyst, business intelligence, analytics, tableau, power bi |
| DATA ENGINEER | data engineer, etl, data pipeline, data warehousing, spark |
| DEVOPS ENGINEER | devops, site reliability, sre, infrastructure, ci/cd |
| BACKEND DEVELOPER | backend, back-end, server-side, api developer |
| FRONTEND DEVELOPER | frontend, front-end, css, react developer |
| FULL STACK DEVELOPER | full stack, full-stack, fullstack |
| SOFTWARE ENGINEER | software engineer, software developer, application developer |
| SECURITY ENGINEER | security engineer, cybersecurity, penetration testing, infosec |
| CLOUD ARCHITECT | cloud architect, cloud engineer, aws architect, gcp |
| PRODUCT/PROJECT MANAGER | product manager, scrum master, project management |
| UX DESIGNER | ux designer, user experience, ui/ux, interaction design |
| MOBILE DEVELOPER | mobile developer, ios developer, android developer, react native |
| QA ENGINEER | qa engineer, test engineer, quality assurance, automation tester |
| SYSTEMS/DATABASE/NETWORK ADMIN | sysadmin, dba, network admin, ccnp, ccna |

**Seniority Extraction** — regex-based pattern matching:
- "principal/staff/fellow/distinguished" → principal
- "senior/sr/lead" → senior
- "mid-level/intermediate" → mid
- "junior/jr/entry-level" → entry

**Experience Extraction** — regex patterns: "X+ years", "X-Y years", "minimum of X years", "at least X years"

**Required vs Preferred Splitting** — skills detected in "nice to have" / "preferred" / "a plus" / "bonus" clauses are bucketed as preferred; all others as required.

**Query Enrichment** — category signal prepended to original JD text for embedding: `"DATA SCIENTIST role. {original JD}"`

---

### 4.5 Cross-Encoder Scorer

**File:** `backend/app/reranking/cross_encoder.py`

- Model: `cross-encoder/ms-marco-MiniLM-L-6-v2`
- Scores (query, document) pairs as relevance logits
- Logits converted to [0, 1] via sigmoid: `1 / (1 + exp(-clip(logit, -50, 50)))`
- Handles arbitrary batch sizes via the batched wrapper

---

### 4.6 Batched Cross-Encoder & Circuit Breaker

**File:** `backend/app/reranking/batched_ce.py`

Thread-safe wrapper for the cross-encoder with **three safety mechanisms**:

**Backpressure:** Maximum 200 pending batch items queued. If exceeded, callers get `RuntimeError` immediately instead of unbounded memory growth.

**Timeout:** Each `score_pairs()` call blocks at most `ce_timeout_ms` (default 15s). If the model stalls, the caller gets a timeout error rather than hanging forever.

**Circuit Breaker:** After 3 consecutive `predict()` failures, switches to **open** state. Subsequent callers get zero scores returned instantly (fast path) without hitting the broken model. After 30s cooldown, auto-advances to **half-open**, letting the next call probe the model. Success closes the circuit; another failure resets the timer.

```
State machine:
  CLOSED → (3 failures) → OPEN → (30s cooldown) → HALF_OPEN → (success) → CLOSED
                                                            → (failure) → OPEN
```

The background drain thread accumulates requests from multiple concurrent callers into a single `model.predict()` call (max batch size 64), improving GPU utilization under concurrent load.

---

### 4.7 Resume Ranker & Composite Scoring

**File:** `backend/app/reranking/ranker.py`

The `ResumeRanker` takes retrieved candidates and reranks them with an enhanced composite score. Key behaviors:

**Cross-Encoder Degradation Handling:** If all CE scores are near-zero (< 0.001), assumes the CE circuit breaker is open or the model failed. Automatically redistributes CE weight across remaining components:

| Component | Normal | CE Fallback |
|-----------|--------|-------------|
| CE score | 0.40 | — |
| Skill composite | 0.25 | 0.35 |
| Category | 0.15 | 0.25 |
| Experience | 0.10 | 0.20 |
| Seniority | 0.10 | 0.20 |

**Experience Scoring:**
- If JD specifies required years and candidate has experience: `min(exp / required, 2.0) / 2.0` (capped at 2× for score=1.0)
- If candidate has experience but no JD requirement: `min(exp / 15, 1.0)` (normalized to 15yr ceiling)
- If unknown: 0.3 (neutral)

**Seniority Scoring — derived from experience years:**
- ≥10 years → principal
- ≥5 years → senior
- ≥2 years → mid
- <2 years → entry

**Seniority Alignment:**
- Exact match: 1.0
- 1 level off: 0.6
- 2 levels off: 0.3
- 3 levels off: 0.1

---

### 4.8 Skill Extraction & Matching

**File:** `backend/app/analysis/skill_matcher.py`

**Skill Extraction** uses regex word-boundary patterns against a hardcoded list of ~180 known skills (`ALL_SKILLS`). The taxonomy covers:
- Programming languages (Python, Go, Rust, Java, ...)
- Web frameworks (React, Django, FastAPI, Spring, ...)
- Data science & ML (TensorFlow, PyTorch, LangChain, RAG, ...)
- BI & visualization (Tableau, Power BI, Looker, ...)
- Cloud platforms (AWS, GCP, Azure, ...)
- DevOps & infrastructure (Docker, Kubernetes, Terraform, ...)
- Databases (PostgreSQL, MongoDB, Redis, Snowflake, ...)
- API & architecture (REST, GraphQL, microservices, ...)
- Version control & tools (Git, Jira, Agile, ...)
- Security (cybersecurity, OAuth, encryption, ...)
- Soft skills (leadership, communication, problem solving, ...)

**Skill Matching** compares JD-extracted skills against resume-extracted skills:
- Exact string match: `s in resume_set`
- Graph-based related match: if a JD skill has graph relations overlapping resume skills
- Composite ratio: `(exact + 0.7 × related) / (exact + related + gap)`

**Known limitation:** Hardcoded taxonomy misses skills not in the list. Synonym handling relies on the skill graph — without graph edges between synonyms like "NLP" and "natural language processing", they're treated as separate skills.

---

### 4.9 Resume Parser

**File:** `backend/app/analysis/parser.py`

Parses resume text into structured sections using section-header detection:

**Sections extracted:**
- **summary** — objective, profile, about me
- **experience** — work history, employment, professional experience
- **education** — degrees, institutions, certifications
- **skills** — technical skills, competencies, expertise
- **certifications** — licenses, certificates
- **projects** — open source, personal projects

**Experience Years:** Extracts the longest numeric duration from experience section text using patterns like "2018 – 2023", "5 years", "Jan 2019 to Present".

**Education Level:** Detects highest degree from keywords (PhD, Master, Bachelor, Associate, Diploma, High School) in the education section.

---

### 4.10 Section Chunker

**File:** `backend/app/embedding/chunker.py`

Splits parsed resumes into section-level chunks for multi-vector retrieval. Each chunk is embedded independently, allowing queries to match against the most relevant section.

**Section weights (for score aggregation):**
- Experience: 0.40
- Skills: 0.30
- Summary: 0.10
- Education: 0.10
- Certifications: 0.05
- Projects: 0.05

Empty or too-short sections (< 10 chars) are skipped. If no indexed sections exist (unstructured text), creates a single "full" chunk at weight 1.0.

---

### 4.11 Explanations: Template & LLM

**Files:** `backend/app/explanation/template.py`, `backend/app/explanation/local_llm.py`

**TemplateExplainer** (always available):
- Maps resume category to domain keyword lists (10 categories mapped)
- Cross-references JD-specific skills against resume text
- Produces score-band templates: "Strong/relevant/limited {category} candidate"
- Includes matched/missing counts and category-familiarity signals
- Fast, deterministic, zero dependencies beyond the loaded resume data

**LocalLLMExplainer** (optional, gated by `USE_LOCAL_LLM=true`):
- Model: `Qwen/Qwen2.5-1.5B-Instruct`
- Lazy-loaded: first call to `/explain` triggers download (~3GB RAM)
- Prompt with delimiter isolation to prevent injection (JD/resume data in delimited blocks)
- Temperature 0.3 for deterministic output
- Generated with `model.generate()`, max 256 new tokens
- Falls back to TemplateExplainer on failure
- Structured return: explanation paragraph + key strengths + key gaps

**Explain endpoint logic (three-tier fallback):**
```
1. Ollama backend enabled? → OllamaClient.generate(model, prompt)
   success? → return structured explanation
2. Transformers enabled + LocalLLMExplainer available?
   Lazy-init if needed (created on first request even when startup config
   had USE_LOCAL_LLM=false) → llm.explain(jd, resume, score)
   success? → return structured explanation
3. Always: TemplateExplainer → return keyword-based explanation
```

---

### 4.12 Skill Graph Ontology

**File:** `backend/app/analysis/skill_graph.py`

Hand-crafted relationship graph covering ~40 skill clusters with bidirectional edges. Models **ecosystem relationships** rather than synonyms:

| Cluster | Example Edges |
|---------|---------------|
| Python | Django, Flask, FastAPI, pandas, NumPy, PyTorch, LangChain, MLflow |
| JavaScript | React, Vue, Angular, Node.js, Express, TypeScript, Svelte |
| React | Next.js, TypeScript, Tailwind, Webpack, Vite |
| Machine Learning | Deep Learning, NLP, Computer Vision, PyTorch, TensorFlow, MLOps |
| AWS | Lambda, EC2, S3, DynamoDB, Cloud Computing, Serverless, Terraform |
| Docker | Kubernetes, Helm, CI/CD, Containerization |
| SQL | PostgreSQL, MySQL, BigQuery, Redshift, Snowflake |
| Security | CyberSecurity, OAuth, Encryption, DevSecOps, Authentication |

**Graph-based matching:** When a JD skill has graph entries that overlap with resume skills, the JD skill is considered a "related match" at 70% weight. This provides partial credit for adjacent technologies even when exact skills don't match.

**Known limitation:** The graph models ecosystem adjacency, not synonymy. "Python" relates to "Django" (its framework), but "NLP" and "natural language processing" have no edge between them despite meaning the same thing.

---

### 4.13 Candidate Persona & Intent Understanding

**Files:** `backend/app/analysis/persona.py`, `backend/app/analysis/intent.py`

**CandidatePersona** classifies candidates into 9 role archetypes using keyword signatures, returning role label + confidence:

| Archetype | Confidence Signal |
|-----------|------------------|
| ML Engineer | PyTorch, TF, MLOps, model deployment keywords |
| Data Scientist | A/B testing, stats, SQL, experiment design |
| Full Stack | JavaScript + backend languages, both present |
| Backend | Java, Spring, Go, API design, distributed systems |
| Frontend | React, CSS, TypeScript, UI/UX focus |
| DevOps | K8s, CI/CD, terraform, monitoring |
| Data Engineer | ETL, pipelines, Spark, data warehousing |
| Research Scientist | publications, papers, NeurIPS, methodology |
| Security Engineer | penetration testing, OWASP, secure coding |

Persona confidence is computed from signal density (matching lines / total lines in relevant sections).

**IntentUnderstanding** detects what the JD asks for — 6 intent types extracted via keyword scoring:

| Intent | Example Trigger Phrases |
|--------|----------------------|
| build | "build", "develop", "create", "implement", "architect" |
| improve | "improve", "optimize", "enhance", "refactor", "migrate" |
| deploy | "deploy", "release", "ship", "launch", "maintain" |
| research | "research", "explore", "investigate", "novel", "state-of-the-art" |
| maintain | "maintain", "support", "operate", "monitor", "troubleshoot" |
| evaluate | "evaluate", "assess", "validate", "test", "review" |

Intent confidence uses the match ratio against total intent-related tokens.

---

### 4.14 Skill Maturity Analyzer

**File:** `backend/app/analysis/skill_maturity.py`

Per-skill depth assessment that classifies each detected skill into one of 5 levels with textual evidence:

| Level | Label | Evidence Heuristics |
|-------|-------|-------------------|
| 1 | beginner | Listed as skill, no project/exp context |
| 2 | learning | Used in education, coursework, tutorials |
| 3 | proficient | Applied in 1+ project or work experience |
| 4 | advanced | Deep usage across multiple projects, complex problems |
| 5 | expert | Lead role, mentored others, production-scale systems |

Level detection checks:
- **Section context**: skill in experience/projects → higher level
- **Surrounding cues**: keywords like "led", "designed", "mentored", "production", "scalable" boost level
- **Frequency**: same skill in multiple sections → higher confidence
- **Duration**: years of use inferred from date ranges in surrounding lines

Returns `{skill_name: {level: int, label: str, confidence: float, evidence: [str]}}`.

---

### 4.15 Project Importance Scorer

**File:** `backend/app/analysis/project_scorer.py`

Scores each project extracted from the resume across 7 dimensions:

| Dimension | Description | Scale |
|-----------|-------------|-------|
| difficulty | Technical complexity of the project | 0–1 |
| scale | User/data scale (thousands, millions, etc.) | 0–1 |
| originality | Novel vs. routine implementation | 0–1 |
| business_value | Revenue impact, cost savings, efficiency | 0–1 |
| ai_usage | Use of ML/AI techniques | 0–1 |
| production | Deployed, shipped, or delivered | 0–1 |
| impact | Team/org/customer impact breadth | 0–1 |

Each dimension scored via keyword cues:
- **difficulty cues**: "distributed", "real-time", "high-throughput", "concurrent", "fault-tolerant"
- **scale cues**: "million", "billion", "100k", "99.9%", "global", "petabyte"
- **originality cues**: "novel", "patent", "published", "first-ever", "proprietary"
- **business_value cues**: "revenue", "cost savings", "ROI", "efficiency gain", "conversion"
- **ai_usage cues**: "model", "neural", "prediction", "NLP", "computer vision", "recommendation"
- **production cues**: "deployed", "shipped", "production", "launched", "live"
- **impact cues**: "led", "managed", "cross-functional", "team", "stakeholder"

Each project gets a composite `importance` score (mean of all 7 dimensions, max from any single dimension).

---

### 4.16 Contradiction Detector

**File:** `backend/app/analysis/contradictions.py`

Flags inconsistencies between what the resume claims and what the evidence supports:

| Contradiction Type | Detection Method |
|--------------------|-----------------|
| unsupported_claim | Senior title (lead/head/principal) without years of experience evidence |
| expertise_mismatch | Claims "expert" level for a skill that appears only once |
| context_gap | Senior role but no team/project scale descriptions |
| time_inconsistency | Date overlaps or discontinuous gaps > 2 years unaccounted |

Returns list of `{type: str, evidence: str, severity: "low"|"medium"|"high", explanation: str}`.

Severity rules: title mismatches → high, expertise gaps → medium, context gaps → low.

---

### 4.17 Resume Completeness Scorer

**File:** `backend/app/analysis/completeness.py`

Scores resume completeness across 5 weighted dimensions:

| Dimension | Weight | Scoring Method |
|-----------|--------|----------------|
| section_coverage | 40% | Detects 9 sections via regex (summary, experience, education, skills, certifications, projects, publications, languages, volunteer) |
| content_depth | 25% | Average line length in experience + projects sections |
| contact_info | 15% | Presence of email, phone, LinkedIn, GitHub, portfolio URL |
| quantification | 10% | Presence of numbers, percentages, dollar amounts, scale indicators |
| action_verbs | 10% | Count of strong action verbs (led, developed, designed, implemented, etc.) |

Returns `{score: float, dimensions: {name: {score, weight, details}}, missing_sections: [str], contact_found: bool, strengths: [str], improvements: [str]}`.

Improvements are generated automatically: missing sections → "Add a [section] section", quantification missing → "Add measurable results to your experience descriptions".

---

### 4.18 Score Breakdown Explainer

**File:** `backend/app/explanation/breakdown.py`

Decomposes the composite score into per-judge contributions with natural-language reasoning:

**5 Judges** with fixed weights (before adaptive recalibration):

| Judge | Default Weight | What It Measures |
|-------|---------------|------------------|
| semantic | 0.25 | Cross-encoder + cosine similarity alignment |
| skills | 0.25 | Exact + graph-related skill match ratio |
| experience | 0.20 | Experience years alignment with JD requirement |
| education | 0.10 | Degree level match (PhD→research, BS→professional, etc.) |
| projects | 0.20 | Project importance composite score |

**Output structure:**
```
{
  "composite": float,
  "judge_breakdowns": [
    {"judge": "semantic", "score": 0.82, "weight": 0.25,
     "weighted": 0.205, "reason": "Strong semantic alignment...",
     "key_factors": ["high cosine similarity", "CE confidence above threshold"]}
  ],
  "key_drivers": [{"judge": "semantic", "direction": "up", "magnitude": 0.05}],
  "concerns": [{"judge": "education", "direction": "down", "magnitude": 0.03}]
}
```

---

### 4.19 Adaptive Scoring

**File:** `backend/app/scoring/adaptive.py`

Role-aware weight assignment that replaces default weights when a candidate persona is detected:

**12 Role Profiles:**

| Role | Semantic | Skills | Experience | Education | Projects |
|------|----------|--------|------------|-----------|----------|
| Default | 0.25 | 0.25 | 0.20 | 0.10 | 0.20 |
| AI/ML Engineer | 0.20 | 0.25 | 0.20 | 0.10 | 0.25 |
| Data Scientist | 0.20 | 0.25 | 0.15 | 0.15 | 0.25 |
| Backend Engineer | 0.25 | 0.20 | 0.25 | 0.05 | 0.25 |
| Frontend Engineer | 0.25 | 0.25 | 0.25 | 0.05 | 0.20 |
| Full Stack | 0.25 | 0.25 | 0.25 | 0.05 | 0.20 |
| Data Engineer | 0.20 | 0.25 | 0.20 | 0.10 | 0.25 |
| DevOps | 0.25 | 0.25 | 0.25 | 0.05 | 0.20 |
| Security | 0.25 | 0.25 | 0.25 | 0.05 | 0.20 |
| Research Scientist | 0.15 | 0.20 | 0.20 | 0.15 | 0.30 |
| NLP Engineer | 0.20 | 0.25 | 0.20 | 0.10 | 0.25 |

**Intent Modifiers** — when the JD intent is detected, further adjust weights:

| Intent | Semantic | Skills | Experience | Education | Projects |
|--------|----------|--------|------------|-----------|----------|
| build | +0.05 | +0.05 | — | -0.05 | -0.05 |
| research | -0.05 | — | -0.05 | +0.10 | +0.10 |
| maintain | — | -0.05 | +0.10 | — | -0.05 |

All profiles are normalized to sum to 1.0 after intent modification.

---

### 4.20 Evidence Graph

**File:** `backend/app/scoring/evidence_graph.py`

Builds a traceable tree of inference chains showing how raw resume text leads to each score:

```
root
├── resume_sections
│   ├── experience (evidence text snippets)
│   ├── education
│   ├── skills
│   └── projects
├── entities_extracted
│   ├── skills (name, category, source section)
│   ├── projects (title, dimensions)
│   └── education (degree, institution)
├── skill_maturity_inferences
│   ├── skill → level (evidence from sections)
│   └── confidence source
├── project_importance
│   └── project → dimension scores
├── contradictions
│   └── contradiction → evidence pair
└── persona_classification
    └── role → confidence (signal density)
```

Each node stores: `id`, `type`, `label`, `score`, `confidence`, `evidence_snippet`, `children`.

Output: `{nodes: [EvidenceNode], entity_count: int, inference_count: int, root_nodes: [str]}`.

---

### 4.21 Recommendation Engine

**File:** `backend/app/scoring/recommend.py`

Generates 3 categories of recommendations from analysis results:

**Skill Gaps → Courses:**
Maps missing skills to curated learning resources:
| Skill | Course |
|-------|--------|
| Kubernetes | "Kubernetes in Action" (Udemy) |
| Docker | "Docker for Beginners" (Docker's own) |
| PyTorch | "PyTorch for Deep Learning" (freeCodeCamp) |
| CI/CD | "CI/CD Pipeline" (Udacity) |
| And 6 more mapped skills |

**Alternative Roles:**
Compares the candidate's skill fingerprint (sorted skill vector) against 8 role fingerprints. Top 3 non-matching roles with similarity scores returned.

**Research Areas:**
If persona is research-aligned (Research Scientist/ML Engineer/Data Scientist), suggests 5 curated research areas (LLMs, Multi-modal AI, Causal Inference, Human-AI Interaction, Responsible AI) with descriptions.

Returns: `{skill_courses: [{skill, course, url, relevance}], alternative_roles: [{title, similarity, overlap}], research_areas: [{area, description}]}`.

---

### 4.22 Self-Evaluation

**File:** `backend/app/scoring/self_eval.py`

Four consistency checks that estimate overall analysis quality and produce a confidence adjustment:

| Check | Method | Penalty |
|-------|--------|---------|
| judge_consistency | Flags if any judge deviates >0.35 from composite | -0.05 per outlier judge |
| persona_intent_alignment | Mismatch between persona (e.g. "Data Scientist") and intent (e.g. "build") | -0.10 if mismatched |
| skill_maturity_evidence | Skill with "advanced"/"expert" label but no project evidence | -0.10 if found |
| overall_quality | Base: 0.95 if ≥3 checks pass, 0.80 if ≥2, else 0.60 | quality_score directly |

Returns: `{quality_score: float, warnings: [str], inconsistencies: [str], corrections: [str], confidence_adjustment: float}`.

The `confidence_adjustment` ranges from 0.0 (no issues) to -0.3 (multiple issues), applied to the composite score.

---

### 4.23 Benchmark Harness

**Files:** `backend/app/evaluation/benchmark.py`, `scripts/run_benchmark.py`

Compares system analysis output against GPT-4o-mini evaluations on standardized test cases:

**5 Default Test Cases:**
- `ds_001`: Data Scientist — strong match (5yr exp, MSc, ML skills)
- `swe_001`: SWE — mismatch (full-stack vs backend/distributed systems)
- `mle_001`: MLE — strong match (PyTorch, K8s, MLOps)
- `no_match_001`: Graphic Designer — no match (creative vs backend engineering)
- `partial_001`: Data Analyst — partial (SQL/Python skills but no ML)

**Metrics computed:**
- `accuracy`: fraction of cases where system-GPT score delta < 0.15
- `avg_score_delta`: mean absolute score difference
- `skill_agreement`: Jaccard-style overlap of matched skill lists
- Per-case: score_delta, skill_overlap, score_aligned flag

**Fallback:** When GPT API is unavailable, uses a keyword-based heuristic scorer.

---

### 4.24 Candidate Profile Store

**Files:** `backend/app/memory/profile_store.py`

Persistent cross-session memory for candidate knowledge — profiles accumulate with each analysis:

**Fingerprinting:**
- Deterministic SHA-256 fingerprint from normalized resume text (first 16 hex chars)
- Same resume text → same fingerprint across sessions

**Schema:**
```sql
candidates (fingerprint TEXT PK, name, email, created_at, updated_at, profile_json)
analyses (id INTEGER PK AUTO, fingerprint FK, timestamp, job_description, score, result_json)
```

**Profile fields accumulated:**
- `total_analyses`: count of analyses performed
- `skill_history`: per-skill progression `[{level, confidence, timestamp}]`
- `past_scores`: array of scores from each analysis
- `past_jds`: last 10 JD previews

**Integration:** `enrich_with_memory()` is called at the end of analyze pipeline. For returning candidates, adds `_memory` block with `total_analyses`, `score_trend`, `previous_best`, `previous_count`.

---

### 4.25 Capability Inferrer

**File:** `backend/app/knowledge/capability_inferrer.py`

Evidence-weighted capability detection that infers what a candidate CAN DO beyond keyword overlap. Unlike the KG's `infer_concepts()` which uses entity-name matching, this module receives source-type metadata and weights evidence accordingly.

**Source Weights (how much an entity mention counts):**

| Source | Weight | Rationale |
|--------|--------|-----------|
| project/implementation | 1.0 | Strongest — actually built something |
| experience/role | 0.9 | Used professionally |
| research/publication | 0.9 | Deep domain work |
| open_source/hackathon | 0.8 | Initiative evidence |
| education | 0.5 | Academic exposure |
| skills-list | 0.3 | Claimed but unverified |
| summary | 0.2 | Weak self-description |

**11 Capabilities Defined:**

| Capability | Threshold | Example Entities |
|------------|-----------|-----------------|
| Large Language Models | 0.5 | GPT, Llama, Mistral, RAG, LangChain, vector database |
| Information Retrieval | 0.5 | BM25, FAISS, Elasticsearch, cross-encoder, reranking |
| Computer Vision | 0.5 | CNN, YOLO, ResNet, OpenCV, segmentation |
| Backend Engineering | 0.4 | FastAPI, Django, PostgreSQL, Kafka, microservices |
| MLOps & Infrastructure | 0.5 | Docker, K8s, MLflow, CI/CD, model serving |
| Data Engineering | 0.5 | Spark, Airflow, ETL, Snowflake, dbt |
| Full Stack Development | 0.5 | React, Next.js, TypeScript, Node.js |
| Research & Applied Science | 0.4 | Publication, experiment, SOTA, benchmarking |
| Cloud Engineering | 0.4 | AWS, GCP, Azure, Terraform |
| Systems Programming | 0.4 | Rust, C++, Go, embedded, low-latency |
| Generative AI | 0.5 | Diffusion, GAN, Stable Diffusion, code generation |

**Confidence formula:**
```
confidence = min(total_weighted_evidence / 2.0, 1.0)
confidence += min(diverse_source_count × 0.05, 0.2)  // diversity bonus
```

The diversity bonus rewards capabilities demonstrated across multiple source types (e.g., both project + education + skills-list), which is a stronger signal than all evidence coming from one type.

**Key functions:**
- `infer_capabilities(entity_names, entity_source_map, kg_inferred_concepts, section_types)` → list of capability dicts with evidence
- `build_source_map(profile)` → builds entity→[section_types] mapping from StructuredProfile

**Integration:** Called in analyze.py Phase 1b after KG inference. Results appear in the response as `inferred_capabilities[]` (frontend renders confidence-colored badges with expandable evidence).

---

### 4.26 JD Profile Builder

**File:** `backend/app/knowledge/jd_profile.py`

Expands explicit JD requirements into implicit expectations using ontology and knowledge graph. A job description asking for "RAG" implies the candidate should know vector search, embeddings, chunking, and hybrid retrieval — even if those aren't explicitly listed.

**How it works:**

1. **JD Section Detection** — Regex patterns detect sections (requirements, nice_to_have, responsibilities, benefits, company)
2. **Explicit Entity Extraction** — `expand_entity()` from KG returns skill/concept entities in the JD text
3. **Implicit Expansion** — 20 skill-level expansions + 9 multi-word phrase patterns map explicit skills to implied competencies:
   - `"rag"` → vector_search, embeddings, retrieval, chunking, reranking
   - `"scalable AI"` → distributed_systems, load_testing, performance_optimization
   - `"kubernetes"` → docker, helm, service_mesh, CI/CD
   - `"production-grade"` → testing, monitoring, deployment, reliability
4. **Seniority Detection** — Regex patterns for principal/senior/mid/entry level
5. **Experience Type** — Research vs startup vs academic vs industry classification
6. **Years Requirement** — Extracts "X+ years", "X-Y years" patterns

**Expansion sources:**

| Source | Weight | Example |
|--------|--------|---------|
| IMPLICIT_EXPANSIONS (20 skills) | 0.5–0.9 | "machine_learning" → deep_learning, feature_engineering |
| PHRASE_EXPANSIONS (9 patterns) | 0.4–0.8 | "production-grade" → testing, monitoring, reliability |
| KG entity expansion | 0.5 | Related concepts from knowledge graph |

**Key functions:**
- `build_jd_profile(jd_text, intent_classifier)` → dict with explicit + implicit skills, seniority, experience years, role type
- `classify_seniority(text)` → principal/senior/mid/entry or None
- `classify_experience_type(text)` → research/startup/academic/industry
- `extract_years_requirement(text)` → int or None

**Integration:** Called in analyze.py Phase 1c. Results appear in response as `jd_profile` with `implicit_expectations[]` (top-6 weighted implicit skills displayed on frontend as weight-badges).

---

## 5. API Reference

### Endpoints

| Method | Path | Description | Rate Limited |
|--------|------|-------------|--------------|
| GET | `/health` | System status, models, index, circuit breaker, LLM config | No |
| POST | `/search` | Match JD against indexed resumes | Yes |
| POST | `/rank` | Rerank specific resume IDs | Yes |
| POST | `/explain` | Generate match explanation for one resume | Yes |
| POST | `/analyze` | Full 7-phase single resume analysis (Phase 1–7) | Yes |
| POST | `/analyze/batch` | Analyze 1–50 PDF resumes with same JD | Yes |
| GET | `/settings` | Current runtime settings (merged with startup config) | No |
| PUT | `/settings` | Update runtime settings (persisted to `data/settings.json`) | No |
| GET | `/settings/llm` | Ollama status, installed models, active backend | No |
| POST | `/settings/llm/pull` | Pull an Ollama model by name | No |
| POST | `/settings/llm/use` | Switch active LLM backend (ollama or transformers) | No |
| GET | `/v1/models` | Available models in OpenAI-compatible format | No |
| POST | `/v1/chat/completions` | Chat completion proxied to Ollama (OpenAI format) | No |

### GET /health

```
Response 200:
{
  "status": "ok" | "degraded",
  "models_loaded": true | false,
  "index_size": 96,
  "llm_available": true | false,
  "llm_config": {
    "model": "Qwen/Qwen2.5-1.5B-Instruct",
    "use_local_llm": false
  },
  "circuit_breaker": {
    "circuit_state": "closed" | "open" | "half_open",
    "circuit_failures": 0
  } | null
}
```

### POST /search

```
Request:
{
  "job_description": "Looking for a data scientist with Python and ML experience",
  "top_k": 10        // 1–50, default 10
}

Response 200:
{
  "query_id": "uuid-string",
  "results": [
    {
      "resume_id": "res_042",
      "score": 0.87,
      "rank": 1,
      "category": "DATA SCIENCE",
      "skills": "Python, Machine Learning, SQL, TensorFlow",
      "education": "MS in Computer Science",
      "experience": "5 years building ML models at a fintech startup",
      "experience_years": 5.0
    }
  ],
  "latency_ms": 1234.56
}
```

### POST /rank

```
Request:
{
  "job_description": "Need a React developer with TypeScript",
  "resume_ids": ["res_001", "res_015", "res_032"],
  "top_k": 10
}

Response 200:
{ "results": [ /* same shape as /search */ ] }
```

### POST /analyze

```
Request: multipart/form-data
  resume: <PDF file>           (max 10 MB, PDF only)
  job_description: string

Response 200 — contains all analysis phases:

{
  "score": 0.72,
  "base_score": 0.70,
  "matched_skills": ["python", "sql", "machine learning"],
  "related_skills": ["django", "flask"],
  "gaps": ["kubernetes", "docker"],
  "extra_skills": ["react", "typescript"],
  "suggestions": [
    "Add kubernetes experience to your resume..."
  ],
  "explanation": "Resume shows moderate alignment (72%)...",
  "experience_years": 5.0,
  "education_level": "masters",
  "has_degree": true,

  "persona": {
    "role": "data_scientist",
    "confidence": 0.87,
    "reasoning": "Strong signals: Python, ML, stats, experiment design"
  },
  "intent": {
    "primary": "build",
    "confidence": 0.72,
    "all_intents": {"build": 0.72, "improve": 0.45, "deploy": 0.30}
  },
  "tech_evolution": {
    "pytorch": {"category": "deep_learning_framework", "confidence": 0.95},
    "tensorflow": {"category": "deep_learning_framework", "confidence": 0.95}
  },
  "skill_maturity": {
    "python": {"level": 4, "label": "advanced", "confidence": 0.85,
               "evidence": ["Multiple projects using Python", "Lead role"]},
    "sql": {"level": 3, "label": "proficient", "confidence": 0.70,
            "evidence": ["Used in 2 work experiences"]}
  },
  "project_importance": [
    {"title": "Fraud Detection System",
     "importance": 0.82,
     "dimensions": {"difficulty": 0.7, "scale": 0.9, "originality": 0.5,
                    "business_value": 0.9, "ai_usage": 0.8, "production": 0.9,
                    "impact": 0.8}}
  ],
  "contradictions": [
    {"type": "expertise_mismatch", "evidence": "Claims 'expert' Python with 1 mention",
     "severity": "medium", "explanation": "Expert label contradicted by usage depth"}
  ],
  "completeness": {
    "score": 0.75,
    "dimensions": [
      {"name": "section_coverage", "score": 0.80, "weight": 0.40, "details": "Found 6/9 sections"},
      {"name": "content_depth", "score": 0.70, "weight": 0.25, "details": "Good line depth"}
    ],
    "missing_sections": ["publications", "volunteer"],
    "contact_found": true,
    "strengths": ["Strong section coverage", "Contact info present"],
    "improvements": ["Add measurable results to experience descriptions"]
  },
  "score_breakdown": {
    "composite": 0.72,
    "judge_breakdowns": [
      {"judge": "semantic", "score": 0.78, "weight": 0.25,
       "weighted": 0.195, "reason": "Strong semantic alignment in skills domain"},
      {"judge": "skills", "score": 0.65, "weight": 0.25,
       "weighted": 0.162, "reason": "5/8 required skills matched"}
    ],
    "key_drivers": [{"judge": "semantic", "direction": "up", "magnitude": 0.05}],
    "concerns": [{"judge": "education", "direction": "down", "magnitude": 0.03}]
  },
  "adaptive_scoring": {
    "profile_used": "data_scientist",
    "weights": {"semantic": 0.20, "skills": 0.25, "experience": 0.15,
                "education": 0.15, "projects": 0.25},
    "intent_modified": true,
    "final_score": 0.72
  },
  "evidence_graph": {
    "nodes": [...],
    "entity_count": 24,
    "inference_count": 12,
    "root_nodes": ["resume_sections", "entities_extracted"]
  },
  "recommendations": {
    "skill_courses": [
      {"skill": "kubernetes", "course": "Kubernetes in Action",
       "url": "udemy.com/k8s", "relevance": "high"}
    ],
    "alternative_roles": [
      {"title": "ML Engineer", "similarity": 0.78, "overlap": 6}
    ]
  },
  "evaluation": {
    "quality_score": 0.95,
    "warnings": [],
    "confidence_adjustment": 0.0
  },
  "confidence": {
    "overall": 0.88,
    "components": {"semantic": 0.90, "skills": 0.85, "maturity": 0.75},
    "warnings": []
  },
  "_memory": {
    "total_analyses": 3,
    "score_trend": 0.68,
    "previous_best": 0.74,
    "previous_count": 2
  }
}
```

★ Insight
─────────────────────────────────────
The analyze response now carries 20+ keys across 7 analysis phases. Each module wraps its output in try/except so one module failure doesn't block the others. The return dict is assembled in `_analyze_single()` in `analysis/api.py` with all optional keys defaulting to `None` if their module errored.
─────────────────────────────────────────────────

### POST /analyze/batch

```
Request: multipart/form-data
  resumes: <PDF files[]>        (max 50 files, each max 10 MB)
  job_description: string

Response 200:
{
  "results": [
    {
      "filename": "resume1.pdf",
      "rank": 1,
      "score": 0.85,
      "matched_skills": [...],
      "gaps": [...],
      "suggestions": [...],
      "explanation": "...",
      "education_level": "phd",
      "has_degree": true
    }
  ],
  "errors": [
    { "filename": "corrupt.pdf", "error": "Could not read PDF" }
  ],
  "total": 4,
  "failed": 1
}
```

### POST /explain

```
Request:
{
  "job_description": "Senior data scientist with NLP experience",
  "resume_id": "res_042",
  "score": 0.85
}

Response 200:
{
  "explanation": "Candidate demonstrates strong data science experience...",
  "key_strengths": ["python", "machine learning", "nlp"],
  "key_gaps": ["scikit-learn", "data visualization"]
}
```

### GET /settings

Returns current runtime overrides merged with startup defaults.

```
Response 200:
{
  "embedding_model": "all-MiniLM-L6-v2",
  "cross_encoder_model": "cross-encoder/ms-marco-MiniLM-L-6-v2",
  "host": "0.0.0.0",
  "port": 8000,
  "log_level": "info",
  "use_local_llm": true,
  "llm_backend": "transformers",
  "llm_model": "Qwen/Qwen2.5-1.5B-Instruct",
  "ollama_model": "qwen3:8b",
  "top_k_retrieve": 100,
  "top_k_rerank": 10,
  "bm25_k1": 1.5,
  "bm25_b": 0.75,
  "bm25_delta": 0.5,
  "ce_batch_size": 32,
  "cors_origins": "*"
}
```

### PUT /settings

Update runtime settings. Only included fields change; omitted fields keep current value. Persisted to `data/settings.json`.

```
Request:
{ "use_local_llm": true, "llm_backend": "ollama", "llm_model": "qwen3:8b" }
```
Response: same shape as GET /settings with updates applied.

### GET /settings/llm

Ollama daemon status and locally installed models.

```
Response 200:
{
  "ollama_available": true,
  "installed_models": [
    { "name": "qwen3:8b", "size": "4.9GB", "modified": "2026-06-21T18:24:15+05:30" }
  ],
  "current_backend": "ollama",
  "current_model": "qwen3:8b",
  "ollama_model": "qwen3:8b",
  "use_local_llm": true
}
```

### POST /settings/llm/pull

Pull an Ollama model by name. Blocks until download completes.

```
Request:  { "name": "llama3.2:3b" }
Response: { "ok": true, "model": "llama3.2:3b" }
```

### POST /settings/llm/use

Switch active LLM backend (`ollama` or `transformers`).

```
Request:
{ "backend": "ollama", "model": "qwen3:8b" }
Response 200:
{ "ok": true, "backend": "ollama", "model": "qwen3:8b",
  "note": "Settings saved. The explain endpoint will use the new model on next request." }
```

### GET /v1/models

OpenAI-compatible model listing from Ollama.

```
Response 200:
{
  "object": "list",
  "data": [
    { "id": "qwen3:8b", "object": "model", "created": 0, "owned_by": "ollama" }
  ]
}
```

### POST /v1/chat/completions

OpenAI-compatible chat proxied to Ollama. Point any OpenAI-compatible tool at `http://localhost:8000/v1`.

```
Request:
{
  "model": "qwen3:8b",
  "messages": [{ "role": "user", "content": "Hello" }],
  "temperature": 0.7
}
Response 200:
{
  "id": "chatcmpl-1",
  "object": "chat.completion",
  "created": 0,
  "model": "qwen3:8b",
  "choices": [{
    "index": 0,
    "message": { "role": "assistant", "content": "Hello!" },
    "finish_reason": "stop"
  }]
}
```

---

## 6. Configuration Reference

All configuration is via environment variables (read by `pydantic-settings` from `backend/.env`).

### Model Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | SentenceTransformer model for dense embeddings. ~90MB. 384-dim. |
| `CROSS_ENCODER_MODEL` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Cross-encoder for pairwise relevance scoring. ~500MB. |
| `LLM_MODEL` | `Qwen/Qwen2.5-1.5B-Instruct` | Local LLM for explanation generation. ~3GB RAM. Lazy-loaded. |
| `USE_LOCAL_LLM` | `false` | Enable local LLM. Set to `true` to download ~3GB on first explanation. |

### FAISS Index Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `FAISS_INDEX_TYPE` | `HNSW` | Index type: `FlatIP` (brute-force, exact), `IVFFlat` (approximate, fast), `HNSW` (graph, balanced) |
| `FAISS_HNSW_M` | `32` | HNSW edges per node. 16–64 range. Higher = more accurate, more memory. |
| `FAISS_IVF_NLIST` | `100` | IVF centroids. ≈√N is a good starting point. |
| `FAISS_IVF_NPROBE` | `10` | IVF clusters searched per query. Higher = more accurate, slower. |
| `FAISS_USE_MMAP` | `false` | Memory-map index instead of full RAM load. Useful for large indices. |

### Retrieval Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `TOP_K_RETRIEVE` | `100` | Candidates retrieved from FAISS + BM25 before reranking. |
| `TOP_K_RERANK` | `10` | Candidates returned after composite reranking. |
| `BM25_K1` | `1.5` | BM25 term saturation parameter. Higher = more weight to term frequency. |
| `BM25_B` | `0.75` | BM25 length normalization. 0 = no normalization, 1 = full. |
| `BM25_DELTA` | `0.5` | BM25+ delta. Higher relevance boost. Prevents penalizing longer docs. |

### Cross-Encoder Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `CE_BATCH_SIZE` | `32` | Max pairs per predict() call. Lower if OOM on low-memory GPUs. |
| `CE_TIMEOUT_MS` | `15000` | Caller timeout per score_pairs() call. 0 = no timeout. |

### Server Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `HOST` | `0.0.0.0` | Bind address. |
| `PORT` | `8000` | Server port. |
| `LOG_LEVEL` | `info` | Python logging level. |
| `CORS_ORIGINS` | `*` | Comma-separated allowed origins. `*` for all. |
| `RANDOM_SEED` | `42` | Reproducibility seed for dataset generation. |
| `OLLAMA_HOST` | — | Ollama server URL. Auto-discovers `localhost:11434`, `host.docker.internal:11434`, `172.17.0.1:11434`. |

### Database Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_PATH` | `data/processed/database.sqlite` | SQLite database file path. |
| `DB_POOL_MAX` | `20` | Max SQLite connections in thread pool. |

### Docker Compose

| Variable | Default | Description |
|----------|---------|-------------|
| `BACKEND_HOST_PORT` | `8000` | Host port mapped to backend container. |
| `FRONTEND_HOST_PORT` | `3000` | Host port mapped to frontend container. |
| `OLLAMA_HOST` | `http://host.docker.internal:11434` | Ollama URL for container (set in docker-compose.yml). |

### Analysis Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `USE_LOCAL_LLM` | `false` | Enable Qwen2.5-1.5B for rich explanations (~3GB RAM, lazy-loaded). Can be toggled at runtime via PUT /settings. |
| `PROFILE_STORE_ENABLED` | `true` | Enable candidate knowledge memory (SQLite). |
| `PROFILE_DB_PATH` | `data/candidate_memory.db` | Path to profile store database. |

---

## 7. Frontend Architecture

### Structure

```
frontend/
  src/
    api/
      client.ts            # API client: fetch wrappers with timeout, signal composition,
                           # error types (ApiError with isRateLimit/isServerError)
                           # TypeScript interfaces for 20+ analysis response fields:
                           #   AnalyzeResponse, SkillMaturityRecord, ProjectDimensionScores,
                           #   ContradictionFlag, CompletenessInfo, JudgeBreakdownItem,
                           #   ScoreBreakdown, AdaptiveScoringInfo, EvidenceNode,
                           #   SelfEvalInfo, RecommendationItem, ConfidenceMetadata
    app/
      globals.css           # Tailwind base + custom animations (fadeIn, shimmer, pulse)
      layout.tsx            # Root layout with NavBar
      page.tsx              # Home: search bar → results → re-rank flow
      review/page.tsx       # Review: upload resumes → analyze → result display
      health/page.tsx       # Health: system status, component checks, circuit breaker
    components/
      Icons.tsx              # 11 SVG icon components (16×16, currentColor, stroke-based)
      NavBar.tsx             # Top navigation: Talent Match brand, links to / and /review
      SearchBar.tsx          # JD textarea with char count, min-length validation, loading state
      ResultCard.tsx         # Candidate card: rank badge, category, score, skill badges,
                             # education, experience, explanation toggle. Stagger animation.
      ResultList.tsx         # Grid of ResultCards + latency display
      MatchScore.tsx         # Color-coded progress bar (green≥70, yellow 40-69, red<40)
      Explanation.tsx        # Expandable explanation panel with skeleton shimmer state
      ReviewResult.tsx       # Full analysis result: dual-view tab (Recruiter / Candidate)
                             # Recruiter: match%, gaps, red flags, persona, intent,
                             #   contradictions, self-eval quality, judge bars, adaptive weights
                             # Candidate: completeness, skill depth, project importance,
                             #   recommendations, score breakdown chart, improvements
      ResumeUpload.tsx       # Drag/drop file uploader with PDF filtering, size limit, removal
      BatchResultList.tsx    # Batch analysis results grid
      SkillMatchPanel.tsx    # Matched/related/gap skills with category coloring
      CompatibilityGauge.tsx # SVG arc gauge with color-coded stroke (animated)
      SuggestionList.tsx     # Bullet list with arrow icons
      ErrorMessage.tsx       # Dismissable error banner
```

### Design System

- **Color Strategy**: Restrained — Signal Blue (#2563EB) as single accent, ≤10% per screen
- **Semantic Colors**: Match scores: green ≥70%, yellow 40-69%, red <40%
- **Typography**: System UI font stack; 16px body base, 14px metadata
- **Icons**: 16×16 SVG components, `currentColor`, `strokeWidth={1.8}` — no dependencies
- **Spacing**: 8px/4pt scale (Tailwind's built-in)
- **Motion**: `animate-fadeIn` (0.4s ease-out) for element entry; reduced-motion media query

### Data Flow

```
Search:
  SearchBar → POST /api/search → candidates → ResultList → ResultCard → Explanation
  Re-rank button → POST /api/rank → re-sorted results

Review:
  ResumeUpload (PDFs) + JD textarea → POST /api/analyze or /api/analyze/batch
    → single: ReviewResult (dual Recruiter/Candidate tabs)
      Recruiter tab:  gauge + persona + intent + contradictions + judge bars
                      + adaptive weights + self-eval + skill panel + explanation
      Candidate tab:  completeness overview + skill depth + project importance
                      + recommendations + score breakdown chart + improvements
    → batch: BatchResultList

Health:
  Page load → GET /api/health → StatusCard grid + CircuitState + LLM availability
```

### Error Handling

- `ApiError` class with typed categories: `isRateLimit` (429), `isServerError` (5xx)
- `fetchWithTimeout` with combined signal (caller abort + timeout abort)
- Retry button shown for network/rate-limit/server errors
- Error boundary at component level
- Graceful degradation: re-rank silently fails, results stay as-is

---

## 8. Dataset & Data Flow

### Data Sources

The `DatasetResolver` loads resume data from (in order of preference):
1. **Hugging Face**: `sachinsenal/resume_dataset` (if `datasets` package is installed)
2. **Local CSV**: `data/sample/sample_resumes.csv` (bundled, always present)

### Sample Data

Bundled ~100 resumes across 27 job categories (software engineer, data scientist, devops, designer, pm, qa, security, etc.). Each resume has structured fields:
- ID, Category (title), Skills (comma-separated), Education, Experience, Certifications, Projects

### Text Cleaning Pipeline

1. Load raw dataset from HF or CSV
2. Replace NaN with empty strings
3. Combine experience + projects into `experience` field
4. Combine education + certifications text
5. Normalize skills into comma-separated format
6. Generate `cleaned_text`: `skills + " " + education + " " + experience`
7. Save cleaned CSV for reproducibility

### Index Build Flow

1. TextCleaner normalizes all resumes
2. DataFrame seeded into SQLite (resumes + job descriptions)
3. TextEncoder encodes all cleaned_text fields into (N, 384) embeddings
4. FAISSIndex builds vector index (HNSW with IDMap)
5. FAISS index + resume IDs saved to disk
6. BM25 index built from SQLite cleaned_text
7. Raw embeddings saved as .npy for evaluation

### Startup Flow

```
Start → load embedding model
      → load FAISS index from disk (or build + save)
      → build BM25 index from SQLite
      → load cross-encoder model
      → wire retriever (encoder + index + bm25)
      → wire ranker (cross-encoder)
      → optionally init LocalLLM (lazy-loaded)
      → warmup models (1 dummy encode + 1 dummy score_pair)
      → serve
```

---

## 9. Testing

### Test Framework

- **Framework**: pytest (configured in `pyproject.toml`)
- **Coverage**: 153 tests across 24 test files covering all modules
- **Database**: In-memory SQLite — no disk artifacts
- **Seed**: `RANDOM_SEED=42` for dataset generation reproducibility

### Test Files

| File | Module Tested | Coverage |
|------|---------------|----------|
| `test_api.py` | API endpoints | Request validation, error handling |
| `test_bm25.py` | BM25+ | Inverted index, search, RRF fusion |
| `test_chunker.py` | SectionChunker | Section splitting, weight assignment |
| `test_cleaner.py` | TextCleaner | Normalization, NaN handling, whitespace |
| `test_config.py` | Settings | Default values, env override |
| `test_database.py` | SQLite | Schema creation, CRUD operations |
| `test_dataset.py` | Dataset generation | JD generation, data loading |
| `test_encoder.py` | TextEncoder | Embedding dimensions, cache behavior |
| `test_index.py` | FAISSIndex | Build, save, load, search |
| `test_jd_analyzer.py` | JDAnalyzer | Category classification, seniority, skills |
| `test_loader.py` | DatasetResolver | CSV/parquet loading, dedup |
| `test_local_llm.py` | LocalLLMExplainer | Prompt construction, fallback |
| `test_metrics.py` | Evaluation metrics | P@K, R@K, MRR, NDCG |
| `test_parser.py` | ResumeParser | Section splitting, experience years, education |
| `test_pdf_extractor.py` | PdfExtractor | PDF text extraction, error handling |
| `test_ranker.py` | ResumeRanker | Composite scoring, CE fallback, ranking |
| `test_retriever.py` | ResumeRetriever | Hybrid search, RRF, enrichment |
| `test_skill_graph.py` | SkillGraph | Related skill lookup, matching |
| `test_skill_matcher.py` | SkillMatcher | Extraction, matching, suggestions |
| `test_template.py` | TemplateExplainer | Explanation generation, fallback |

### Running Tests

```bash
cd backend
uv run python3 -m pytest ../tests/ -v
uv run python3 -m pytest ../tests/ -v --cov=app   # with coverage
```

---

## 10. Evaluation

### Evaluation Script

`scripts/evaluate.py` runs end-to-end evaluation comparing raw FAISS retrieval vs. reranked results.

### Metrics

| Metric | Definition | Usage |
|--------|------------|-------|
| **Precision@K** | `|relevant_in_top_k| / k` | Hits ratio in top results |
| **Recall@K** | `|relevant_in_top_k| / total_relevant` | Coverage of relevant items |
| **MRR** | Reciprocal rank of first relevant result | First-hit quality |
| **NDCG@K** | Discounted cumulative gain (binary relevance) | Ranking quality |

### Evaluation Structure

- Evaluates across all 27 job categories independently
- For each query JD, retrieves and ranks candidates
- Relevance defined by category match (candidate category = JD target category)
- Outputs side-by-side table: raw FAISS vs. reranked metrics per category
- Run via: `docker compose run --rm backend python3 scripts/evaluate.py`

---

## Project Structure

```
Semantic-Talent-Match-Engine/
  ARCHITECTURE.md              # ← This file: full system documentation
  README.md                    # Quick start & overview
  docker-compose.yml           # Backend + frontend services
  backend/
    app/
      analysis/                 # NLP analysis modules
        parser.py               #   Resume section extraction
        pdf_extractor.py        #   PDF text extraction (pypdf)
        skill_graph.py          #   Skill ontology (40+ clusters)
        skill_matcher.py        #   Skill extraction & matching
        jd_analyzer.py          #   JD intent: category, seniority, skills
        chunker.py              #   Section-weighted chunking
        persona.py              #   Candidate role classifier (9 archetypes)
        intent.py               #   JD intent detection (6 types)
        skill_maturity.py       #   Per-skill depth (beginner→expert)
        project_scorer.py       #   7-dimension project importance
        contradictions.py       #   Unsupported claim detection
        completeness.py         #   Resume completeness (5 dimensions)
      api/                      # REST endpoints
        health.py
        search.py
        rank.py
        explain.py
        analyze.py              #   Full 7-phase pipeline orchestrator
        settings.py             #   Runtime config + Ollama client
        openai_proxy.py         #   OpenAI-compatible /v1/* proxy
        rate_limiter.py         #   Sliding-window per-IP
      data/
        cleaner.py              #   Text normalization pipeline
        dataset.py              #   JD generation
        loader.py               #   Dataset loading (HF → CSV fallback)
      embedding/
        encoder.py              #   SentenceTransformer wrapper
        index.py                #   FAISS vector index
        chunker.py              #   Multi-vector chunking
      evaluation/
        metrics.py              #   P@K, R@K, MRR, NDCG
        benchmark.py            #   GPT benchmark harness
      explanation/
        template.py             #   Keyword-template explanations
        local_llm.py            #   Qwen2.5-1.5B LLM explanations
        breakdown.py            #   Per-judge score decomposition
      knowledge/
        capability_inferrer.py  #   Evidence-weighted capability detection
        jd_profile.py           #   JD implicit expectation expansion
      memory/
        profile_store.py        #   Candidate knowledge memory (SQLite)
      models/
        database.py             #   SQLite connection management
        schemas.py              #   Pydantic request/response models
      reranking/
        cross_encoder.py        #   Cross-encoder scorer
        batched_ce.py           #   Thread-safe batched scorer + circuit breaker
        ranker.py               #   Composite score reranker
      retrieval/
        retriever.py            #   Hybrid dense+sparse retrieval
        bm25.py                 #   BM25+ pure-Python implementation
      scoring/
        adaptive.py             #   Role-aware weight profiles (12 roles)
        evidence_graph.py       #   Inference chain traceability
        recommend.py            #   Recommendations (courses, roles, research)
        self_eval.py            #   Self-evaluation (4 consistency checks)
      config.py                 #   Pydantic-settings configuration
      cleanup.py                #   Thread-local resource cleanup
      main.py                   #   FastAPI app factory + lifespan
    data/
      candidate_memory/          #   Profile store DB (gitignored)
      sample/sample_resumes.csv #   Bundled sample data
      processed/                 #   Built indices (gitignored)
      .env.example               #   Config template
    pyproject.toml               #   Dependencies + tool config
    Dockerfile                   #   Multi-stage Python build
    requirements.txt             #   Pinned dependencies
    uv.lock                      #   uv lockfile
  scripts/
    build_index.py               #   Standalone index builder
    evaluate.py                  #   End-to-end evaluation
    generate_sample_data.py      #   Sample resume generator
    generate_benchmark_data.py   #   Benchmark generator
    run_benchmark.py             #   Benchmark runner
    start.sh                     #   Local startup helper
    start_docker.sh              #   Docker startup helper
    find_port.sh                 #   Port-finding utility
  tests/
    conftest.py                  #   pytest fixtures (in-memory DB)
    test_*.py                    #   20 test files
  frontend/
    src/
      app/                       # Next.js pages (search, review, health)
      components/                # UI components (gauge, panels, dual-view)
      api/client.ts              # API client + TypeScript interfaces
    Dockerfile                   # Node.js standalone build
    tsconfig.json                # TypeScript config
    package.json                 # Dependencies
    next.config.js               # Next.js config (API target, standalone)
```
