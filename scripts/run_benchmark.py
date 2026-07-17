#!/usr/bin/env python3
"""
Comprehensive benchmark: accuracy, latency, throughput, and CE impact.

Outputs a JSON report with all metrics for CI tracking.
"""

import json
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

import numpy as np
from app.config import settings
from app.models.database import get_db, close_db
from app.data.dataset import generate_job_descriptions
from app.data.cleaner import TextCleaner
from app.embedding.encoder import TextEncoder
from app.embedding.index import FAISSIndex
from app.retrieval.retriever import ResumeRetriever
from app.reranking.cross_encoder import CrossEncoderScorer
from app.reranking.ranker import ResumeRanker
from app.evaluation.metrics import evaluate_query


def load_models():
    t0 = time.time()
    encoder = TextEncoder(settings.embedding_model)
    encoder.load()
    embed_load_s = time.time() - t0

    index = FAISSIndex()
    assert index.load(settings.faiss_index_path, settings.resume_ids_path), "Index not found"

    t0 = time.time()
    scorer = CrossEncoderScorer(settings.cross_encoder_model)
    scorer.load()
    ce_load_s = time.time() - t0

    retriever = ResumeRetriever(encoder, index, use_hybrid=False)
    ranker = ResumeRanker(scorer)
    return encoder, index, scorer, retriever, ranker, {
        "index_size": index.size(),
        "embedding_model_load_s": round(embed_load_s, 2),
        "cross_encoder_load_s": round(ce_load_s, 2),
    }


def get_category_map(db):
    rows = db.execute("SELECT id, category FROM resumes").fetchall()
    cat_map: dict[str, set[str]] = {}
    for row in rows:
        cat_map.setdefault(row["category"], set()).add(row["id"])
    return cat_map


def benchmark(retriever, ranker, jds, cat_map):
    """Run retrieval + rerank on all JDs, measure all dimensions."""
    results = []
    latencies = {"retrieve_ms": [], "rerank_ms": [], "total_ms": []}

    for jd in jds:
        category = jd["category"]
        relevant = cat_map.get(category, set())
        if not relevant:
            continue

        # Phase 1: retrieval
        t0 = time.time()
        candidates = retriever.retrieve(jd["text"], top_k=100)
        t1 = time.time()
        retrieve_ms = (t1 - t0) * 1000

        retrieved_ids = [c["resume_id"] for c in candidates]
        total_relevant = len(relevant)

        # Raw FAISS metrics
        raw = evaluate_query(relevant, retrieved_ids, total_relevant)

        # Phase 2: rerank
        t0 = time.time()
        ranked = ranker.rerank(jd["text"], candidates, top_k=10)
        t1 = time.time()
        rerank_ms = (t1 - t0) * 1000

        ranked_ids = [r["resume_id"] for r in ranked]
        rerank = evaluate_query(relevant, ranked_ids, total_relevant)

        latencies["retrieve_ms"].append(retrieve_ms)
        latencies["rerank_ms"].append(rerank_ms)
        latencies["total_ms"].append(retrieve_ms + rerank_ms)

        results.append({
            "category": category,
            "jd_id": jd["id"],
            "total_relevant": total_relevant,
            "raw_precision_at_5": raw["precision_at_5"],
            "raw_precision_at_10": raw["precision_at_10"],
            "raw_recall_at_5": raw["recall_at_5"],
            "raw_recall_at_10": raw["recall_at_10"],
            "raw_mrr": raw["mrr"],
            "raw_ndcg_at_5": raw["ndcg_at_5"],
            "raw_ndcg_at_10": raw["ndcg_at_10"],
            "rerank_precision_at_5": rerank["precision_at_5"],
            "rerank_precision_at_10": rerank["precision_at_10"],
            "rerank_recall_at_5": rerank["recall_at_5"],
            "rerank_recall_at_10": rerank["recall_at_10"],
            "rerank_mrr": rerank["mrr"],
            "rerank_ndcg_at_5": rerank["ndcg_at_5"],
            "rerank_ndcg_at_10": rerank["ndcg_at_10"],
            "retrieve_ms": round(retrieve_ms, 1),
            "rerank_ms": round(rerank_ms, 1),
            "total_ms": round(retrieve_ms + rerank_ms, 1),
        })

    # Aggregate metrics
    agg = {}
    for metric in [
        "precision_at_5", "precision_at_10", "recall_at_5", "recall_at_10",
        "mrr", "ndcg_at_5", "ndcg_at_10",
    ]:
        raw_vals = [r[f"raw_{metric}"] for r in results]
        rerank_vals = [r[f"rerank_{metric}"] for r in results]
        agg[f"raw_{metric}"] = {
            "mean": round(float(np.mean(raw_vals)), 4),
            "median": round(float(np.median(raw_vals)), 4),
            "min": round(float(np.min(raw_vals)), 4),
            "max": round(float(np.max(raw_vals)), 4),
        }
        agg[f"rerank_{metric}"] = {
            "mean": round(float(np.mean(rerank_vals)), 4),
            "median": round(float(np.median(rerank_vals)), 4),
            "min": round(float(np.min(rerank_vals)), 4),
            "max": round(float(np.max(rerank_vals)), 4),
        }

    # Latency aggregation
    def pctile(vals, p):
        return round(float(np.percentile(vals, p)), 2)

    for phase in ["retrieve_ms", "rerank_ms", "total_ms"]:
        vals = latencies[phase]
        agg[phase] = {
            "p50": pctile(vals, 50),
            "p95": pctile(vals, 95),
            "p99": pctile(vals, 99),
            "mean": round(float(np.mean(vals)), 2),
            "min": round(float(np.min(vals)), 2),
            "max": round(float(np.max(vals)), 2),
        }

    # CE impact: average cross-encoder score improvement
    ce_improvements = [r["rerank_mrr"] - r["raw_mrr"] for r in results]
    agg["cross_encoder_mrr_improvement"] = {
        "mean": round(float(np.mean(ce_improvements)), 4),
        "median": round(float(np.median(ce_improvements)), 4),
    }

    # Throughput
    total_queries = len(results)
    total_time_s = sum(latencies["total_ms"]) / 1000
    agg["throughput"] = {
        "queries_evaluated": total_queries,
        "total_time_s": round(total_time_s, 2),
        "queries_per_second": round(total_queries / max(total_time_s, 0.001), 2),
    }

    return results, agg


def main():
    print("=" * 70)
    print("  Comprehensive Benchmark — Semantic Talent Match Engine")
    print("=" * 70)

    # Load models
    print("\n[1/4] Loading models…")
    encoder, index, scorer, retriever, ranker, load_info = load_models()
    print(f"      Index: {load_info['index_size']} resumes")
    print(f"      Embedding model load: {load_info['embedding_model_load_s']}s")
    print(f"      Cross-encoder load:   {load_info['cross_encoder_load_s']}s")

    # Load data
    print("\n[2/4] Loading data…")
    db = get_db()
    cat_map = get_category_map(db)
    jds = generate_job_descriptions()
    categories_with_data = {k: len(v) for k, v in cat_map.items()}
    print(f"      {sum(categories_with_data.values())} resumes across {len(categories_with_data)} categories")
    print(f"      {len(jds)} job descriptions generated")

    # Warmup
    print("\n[3/4] Warming up models…")
    warmup_jd = jds[0]["text"]
    retriever.retrieve(warmup_jd, top_k=10)
    print("      Warmup complete")

    # Benchmark
    print("\n[4/4] Running benchmark queries…")
    # Use hybrid retriever for best results
    retriever_hybrid = ResumeRetriever(encoder, index, bm25_index=None, use_hybrid=False)
    ranker = ResumeRanker(scorer)
    results, agg = benchmark(retriever_hybrid, ranker, jds, cat_map)
    print(f"      Evaluated {len(results)} queries")

    # Print summary
    print("\n" + "=" * 70)
    print("  ACCURACY (averages)")
    print("=" * 70)
    print(f"  {'Metric':<22} {'Raw FAISS':<14} {'Reranked':<14} {'Change':<14}")
    print(f"  {'-'*22} {'-'*14} {'-'*14} {'-'*14}")
    for metric in ["precision_at_5", "precision_at_10", "recall_at_5", "recall_at_10", "mrr", "ndcg_at_5", "ndcg_at_10"]:
        raw = agg[f"raw_{metric}"]["mean"]
        rerank = agg[f"rerank_{metric}"]["mean"]
        change = rerank - raw
        print(f"  {metric:<22} {raw:<14.4f} {rerank:<14.4f} {change:<+14.4f}")

    print("\n" + "=" * 70)
    print("  LATENCY")
    print("=" * 70)
    print(f"  {'Phase':<22} {'p50':<10} {'p95':<10} {'p99':<10} {'mean':<10}")
    print(f"  {'-'*22} {'-'*10} {'-'*10} {'-'*10} {'-'*10}")
    for phase in ["retrieve_ms", "rerank_ms", "total_ms"]:
        d = agg[phase]
        print(f"  {phase:<22} {d['p50']:<10.1f} {d['p95']:<10.1f} {d['p99']:<10.1f} {d['mean']:<10.1f}")

    print(f"\n  Throughput: {agg['throughput']['queries_per_second']} queries/s")
    print(f"  CE MRR improvement: {agg['cross_encoder_mrr_improvement']['mean']:+.4f} (avg)")

    # Save report
    report = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "settings": {
            "embedding_model": settings.embedding_model,
            "cross_encoder_model": settings.cross_encoder_model,
            "index_size": load_info["index_size"],
            "top_k_retrieve": 100,
            "top_k_rerank": 10,
        },
        "load_info": load_info,
        "aggregate_metrics": agg,
        "per_query": results,
    }

    report_path = Path("data/processed/benchmark_report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\n  Full report saved to {report_path}")

    close_db()
    print("\n" + "=" * 70)
    print("  Benchmark complete.")
    print("=" * 70)

    return agg


if __name__ == "__main__":
    main()
