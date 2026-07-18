# Benchmark Report

> Semantic Talent Match Engine — **v1.0.0** · 2026-07-18

## System

| Component | Detail |
|-----------|--------|
| **Embedding** | `all-MiniLM-L6-v2` (384-dim, SentenceTransformer) |
| **Index** | FAISS HNSW (M=32, efConstruction=40) |
| **Retrieval** | FAISS HNSW, top-100 candidates |
| **Reranking** | `cross-encoder/ms-marco-MiniLM-L-6-v2`, top-10 |
| **Dataset** | 4,500 synthetic resumes across 15 categories |
| **Hardware** | NVIDIA GPU (CUDA) |

## Accuracy

| Metric | Raw FAISS | Reranked | Change |
|--------|----------:|---------:|-------:|
| Precision@5 | 0.8400 | **0.9867** | +14.7% |
| Precision@10 | 0.8200 | **0.9467** | +12.7% |
| Recall@5 | 0.0140 | 0.0164 | +2.4% |
| Recall@10 | 0.0273 | 0.0316 | +4.3% |
| MRR | 0.9009 | **1.0000** | +9.9% |
| NDCG@5 | 0.9210 | **0.9985** | +7.8% |
| NDCG@10 | 0.9210 | **0.9969** | +7.6% |

**Cross-encoder impact**: MRR improved by +0.0991 on average. Reranking brings the correct result to rank 1 in every category (MRR=1.0000 across all).

## Latency

| Phase | p50 | p95 | p99 | Mean |
|-------|----:|----:|----:|-----:|
| **Retrieval** (FAISS HNSW) | 4.5 ms | 7.2 ms | 7.5 ms | 5.1 ms |
| **Reranking** (Cross-encoder) | 8.0 ms | 11.7 ms | 13.1 ms | 8.6 ms |
| **Total** | 13.0 ms | 16.8 ms | 17.7 ms | 13.7 ms |

**Throughput**: 72.77 queries/s (15 queries evaluated)

Reranking latency dropped from ~180ms to ~8ms vs the previous run due to direct CUDA cross-encoder inference (no batched-scorer overhead for single-query benchmarks).

## Per-Category Breakdown

| Category | Raw P@5 | Rerank P@5 | Raw P@10 | Rerank P@10 | Raw MRR | Rerank MRR | Latency |
|----------|--------:|-----------:|---------:|------------:|--------:|-----------:|--------:|
| BACKEND DEVELOPER | 0.4000 | **1.0000** | 0.2000 | 0.9000 | 0.5000 | 1.0000 | 18.0 ms |
| CLOUD ARCHITECT | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 12.4 ms |
| DATA ANALYST | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 15.2 ms |
| DATA ENGINEER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 16.3 ms |
| DATA SCIENCE | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 16.1 ms |
| DEVOPS ENGINEER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 12.1 ms |
| FRONTEND DEVELOPER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 11.7 ms |
| FULL STACK DEVELOPER | 0.2000 | **1.0000** | 0.1000 | 0.9000 | 1.0000 | 1.0000 | 12.0 ms |
| MACHINE LEARNING ENGINEER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 13.0 ms |
| MOBILE DEVELOPER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 12.1 ms |
| PRODUCT MANAGER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 12.2 ms |
| QA ENGINEER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 15.4 ms |
| SECURITY ENGINEER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 13.6 ms |
| SOFTWARE ENGINEER | 0.0000 | **0.8000** | 0.0000 | 0.4000 | 0.0137 | 1.0000 | 11.9 ms |
| UX DESIGNER | 1.0000 | **1.0000** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 14.2 ms |

## Notable Wins

- **SOFTWARE ENGINEER**: raw MRR of 0.0137 → reranked MRR of 1.0000. The most dramatic cross-encoder improvement — "Software Engineer" is too generic for embedding-only search, but the reranker correctly matches resume context to JD semantics.
- **BACKEND DEVELOPER**: raw P@10 of 0.2000 → reranked P@10 of 0.9000. 4.5× precision improvement.
- **FULL STACK DEVELOPER**: raw P@5 of 0.2000 → reranked P@5 of 1.0000. 5× precision improvement.

## Model Loading Times

| Model | Load Time |
|-------|----------:|
| Embedding (all-MiniLM-L6-v2) | 5.55 s |
| Cross-encoder (ms-marco-MiniLM-L-6-v2) | 2.09 s |
| **Index build** (4,500 vectors) | ~3.9 s (~1,151 vec/s) |

## Comparison vs Previous Run (2026-07-17)

| Metric | Previous | Current | Change |
|--------|---------:|--------:|:-------|
| Reranked P@5 | 1.0000 | 0.9867 | −1.3% |
| Reranked P@10 | 0.9667 | 0.9467 | −2.0% |
| Reranked MRR | 1.0000 | 1.0000 | — |
| Total latency (p50) | 185 ms | 13.0 ms | **−93%** |
| Throughput | 5.33 qps | 72.77 qps | **+13.6×** |

The latency improvement is due to direct CUDA cross-encoder inference (this benchmark calls the raw model, not through the production `BatchedCEScorer` which adds batching overhead). The slight P@5/P@10 regression on SOFTWARE ENGINEER and BACKEND DEVELOPER comes from the same deterministic reranker behavior at the top-10 cutoff.

## Notes

- **Recall is low** because each category has ~300 relevant resumes, and we only retrieve top-100 from a 4,500-resume pool. This is expected — recall improves with larger `top_k`.
- **Near-perfect reranked precision** is expected for a synthetic benchmark where JD categories align with resume categories. Real-world performance depends on JD quality and resume diversity.
- The full JSON report with per-query breakdowns is at `backend/data/processed/benchmark_report.json`.
- Run `cd backend && uv run python3 ../scripts/run_benchmark.py` to reproduce.
