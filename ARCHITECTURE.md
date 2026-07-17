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

```
Upload PDF resume(s) + JD text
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
         ┌──────────────────────┐
         │  4. Cosine Similarity│ ←─── dot product (L2-normalized)
         │     resume · JD      │      weight: 0.30 in composite
         └──────────┬───────────┘
                    ▼
         ┌──────────────────────┐
         │  5. Cross-encoder    │ ←─── pair (JD, resume) scored
         │     score_pair       │      weight: 0.50 in composite
         └──────────┬───────────┘
                    ▼
         ┌──────────────────────┐
         │  6. SkillMatcher     │ ←─── extract skills from both texts,
         │     match()          │      compare via exact string +
         │     + graph          │      graph-based related matching
         └──────────┬───────────┘
                    │ matched, gaps, related, extras
                    ▼
         ┌──────────────────────┐
         │  7. Skill ratio      │ ←─── composite = (exact + 0.7×related)
         │     skill_match_ratio│      / (exact + related + gap)
         │                      │      weight: 0.20 in composite
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │  8. Composite Score  │ ←─── 0.50·CE + 0.30·cosine + 0.20·skill_ratio
         │                      │      
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │  9. ResumeParser     │ ←─── sections, experience_years,
         │     parse()          │      education_level, has_degree
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │ 10. SuggestionGen    │ ←─── generate improvement tips from
         │     generate()       │      gaps, matched, extras, score, exp
         └──────────┬───────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │ 11. Response         │
         │ score, matched_skills│
         │ gaps, suggestions,   │
         │ explanation,         │
         │ experience_years,    │
         │ education_level      │
         └──────────────────────┘
```

### Analyze Composite Score

The analyze endpoint uses a different composite formula from the search reranker:

```
score = 0.50 × CE_score + 0.30 × cosine_sim + 0.20 × skill_ratio
```

- **CE_score**: Cross-encoder relevance (0.50 weight)
- **cosine_sim**: Embedding cosine similarity (0.30 weight)
- **skill_ratio**: Skill match ratio with graph-related credit (0.20 weight)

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

**Explain endpoint logic:**
```
if use_local_llm AND LLM is loaded AND loaded successfully:
    return LLM-generated explanation
else:
    return template-based explanation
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

## 5. API Reference

### Endpoints

| Method | Path | Description | Rate Limited |
|--------|------|-------------|--------------|
| GET | `/health` | System status, model loaded, index size, circuit breaker | No |
| POST | `/search` | Match JD against indexed resumes | Yes |
| POST | `/rank` | Rerank specific resume IDs | Yes |
| POST | `/explain` | Generate match explanation for one resume | Yes |
| POST | `/analyze` | Analyze single PDF resume against JD | Yes |
| POST | `/analyze/batch` | Analyze 1–50 PDF resumes (batch) | Yes |

### GET /health

```
Response 200:
{
  "status": "ok" | "degraded",
  "models_loaded": true | false,
  "index_size": 96,
  "llm_available": true | false,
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

Response 200:
{
  "score": 0.72,
  "matched_skills": ["python", "sql", "machine learning"],
  "related_skills": ["django", "flask"],
  "gaps": ["kubernetes", "docker"],
  "suggestions": [
    "Add a kubernetes experience to your resume — the job highlights this skill.",
    "Your experience in django shows relevant backend experience..."
  ],
  "explanation": "Resume shows moderate alignment (72%). Matches 5 of 8 key skill areas.",
  "experience_years": 5.0,
  "education_level": "masters",
  "has_degree": true
}
```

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

---

## 7. Frontend Architecture

### Structure

```
frontend/
  src/
    api/
      client.ts            # API client: fetch wrappers with timeout, signal composition,
                           # error types (ApiError with isRateLimit/isServerError)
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
      ReviewResult.tsx       # Full analysis result: gauge + explanation + skill panel + suggestions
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
    → single: ReviewResult (gauge, skill panel, suggestions)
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
- **Coverage**: 180+ tests across 20 test files covering all modules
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
      api/                      # REST endpoints
        health.py
        search.py
        rank.py
        explain.py
        analyze.py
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
      explanation/
        template.py             #   Keyword-template explanations
        local_llm.py            #   Qwen2.5-1.5B LLM explanations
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
      config.py                 #   Pydantic-settings configuration
      cleanup.py                #   Thread-local resource cleanup
      main.py                   #   FastAPI app factory + lifespan
    data/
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
      app/                       # Next.js pages
      components/                # UI components
      api/client.ts              # API client
    Dockerfile                   # Node.js standalone build
    tsconfig.json                # TypeScript config
    package.json                 # Dependencies
    next.config.js               # Next.js config (API target, standalone)
```
