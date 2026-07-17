# Benchmark Report

> Semantic Talent Match Engine — **v1.0.0** · 2026-07-17

## System

| Component | Detail |
|-----------|--------|
| **Embedding** | `all-MiniLM-L6-v2` (384-dim, SentenceTransformer) |
| **Index** | FAISS HNSW (M=32, efConstruction=40) |
| **Retrieval** | FAISS HNSW, top-100 candidates |
| **Reranking** | `cross-encoder/ms-marco-MiniLM-L-6-v2`, top-10 |
| **Dataset** | 4,500 synthetic resumes across 15 categories |
| **Hardware** | GPU (CUDA) |

## Accuracy

| Metric | Raw FAISS | Reranked | Change |
|--------|----------:|---------:|-------:|
| Precision@5 | 0.8400 | **1.0000** | +16.0% |
| Precision@10 | 0.8200 | **0.9667** | +14.7% |
| Recall@5 | 0.0140 | 0.0167 | +2.7% |
| Recall@10 | 0.0273 | 0.0322 | +4.9% |
| MRR | 0.9009 | **1.0000** | +9.9% |
| NDCG@5 | 0.9210 | **1.0000** | +7.9% |
| NDCG@10 | 0.9210 | **1.0000** | +7.9% |

**Cross-encoder impact**: MRR improved by +0.0991 on average. The reranker consistently brings the correct result to rank 1 across all categories.

## Latency

| Phase | p50 | p95 | p99 | Mean |
|-------|----:|----:|----:|-----:|
| **Retrieval** (FAISS HNSW) | 4.5 ms | 4.7 ms | 4.8 ms | 4.5 ms |
| **Reranking** (Cross-encoder) | 180 ms | 209 ms | 237 ms | 183 ms |
| **Total** | 185 ms | 213 ms | 241 ms | 188 ms |

**Throughput**: 5.33 queries/s (15 queries evaluated)

## Per-Category Breakdown

| Category | Raw P@5 | Rerank P@5 | Raw P@10 | Rerank P@10 | Raw MRR | Rerank MRR | Latency |
|----------|--------:|-----------:|---------:|------------:|--------:|-----------:|--------:|
| BACKEND DEVELOPER | 0.4000 | **1.0000** | 0.2000 | 1.0000 | 0.5000 | 1.0000 | 248 ms |
| CLOUD ARCHITECT | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 185 ms |
| DATA ANALYST | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 162 ms |
| DATA ENGINEER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 198 ms |
| DATA SCIENCE | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 195 ms |
| DEVOPS ENGINEER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 189 ms |
| FRONTEND DEVELOPER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 182 ms |
| FULL STACK DEVELOPER | 0.2000 | **1.0000** | 0.1000 | 1.0000 | 1.0000 | 1.0000 | 190 ms |
| MACHINE LEARNING ENGINEER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 193 ms |
| MOBILE DEVELOPER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 173 ms |
| PRODUCT MANAGER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 168 ms |
| QA ENGINEER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 180 ms |
| SECURITY ENGINEER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 178 ms |
| SOFTWARE ENGINEER | 0.0000 | **1.0000** | 0.0000 | 0.5000 | 0.0137 | 1.0000 | 183 ms |
| UX DESIGNER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 194 ms |

## Notable Wins

- **SOFTWARE ENGINEER**: raw MRR of 0.0137 → reranked MRR of 1.0000. The most dramatic cross-encoder improvement — the category keyword is too generic for embedding alone, but the reranker correctly pairs resume context with job description semantics.
- **BACKEND DEVELOPER**: raw P@10 of 0.2000 → reranked P@10 of 1.0000. Five-fold precision improvement from cross-encoder.
- **FULL STACK DEVELOPER**: raw P@5 of 0.2000 → reranked P@5 of 1.0000. Five-fold precision improvement.

## Model Loading Times

| Model | Load Time |
|-------|----------:|
| Embedding (all-MiniLM-L6-v2) | 9.84 s |
| Cross-encoder (ms-marco-MiniLM-L-6-v2) | 3.86 s |
| **Index build** (4,500 vectors) | 3.90 s (~1,151 vec/s) |

## Notes

- **Recall is low** because each category has ~300 relevant resumes, and we only retrieve top-100 from a 4,500-resume pool. This is expected — recall improves with larger `top_k`.
- **Near-perfect reranked precision** is expected for a synthetic benchmark where JD categories align with resume categories. Real-world performance depends on JD quality and resume diversity.
- The full JSON report with per-query breakdowns is at `backend/data/processed/benchmark_report.json`.
- Run `uv run python scripts/run_benchmark.py` from `backend/` to reproduce.
