#!/usr/bin/env python3
"""Run full evaluation: for each synthetic JD, run retrieval + rerank, compute metrics."""

import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

import logging
logging.basicConfig(level=logging.INFO)

from app.config import settings
from app.models.database import get_db
from app.data.dataset import generate_job_descriptions
from app.embedding.encoder import TextEncoder
from app.embedding.index import FAISSIndex
from app.retrieval.retriever import ResumeRetriever
from app.reranking.cross_encoder import CrossEncoderScorer
from app.reranking.ranker import ResumeRanker


def get_category_map(db) -> dict[str, set[str]]:
    """Map each category to its set of resume IDs."""
    rows = db.execute("SELECT id, category FROM resumes").fetchall()
    cat_map: dict[str, set[str]] = {}
    for row in rows:
        cat_map.setdefault(row["category"], set()).add(row["id"])
    return cat_map


def main():
    print("=" * 60)
    print("Semantic Talent Match Engine — Evaluation")
    print("=" * 60)

    # Load models
    print("\nLoading models...")
    encoder = TextEncoder(settings.embedding_model)
    encoder.load()

    index = FAISSIndex()
    assert index.load(settings.faiss_index_path, settings.resume_ids_path), "Index not found"
    print(f"Index loaded: {index.size()} resumes")

    scorer = CrossEncoderScorer(settings.cross_encoder_model)
    scorer.load()

    retriever = ResumeRetriever(encoder, index)
    ranker = ResumeRanker(scorer)

    # Load data
    db = get_db()
    cat_map = get_category_map(db)
    jds = generate_job_descriptions()

    # Results accumulation
    raw_metrics = {"precision_at_5": [], "precision_at_10": [], "recall_at_5": [], "recall_at_10": [], "mrr": [], "ndcg_at_5": [], "ndcg_at_10": []}
    rerank_metrics = {k: [] for k in raw_metrics}

    # Run evaluation
    evaluated = []
    print(f"\nEvaluating {len(jds)} job descriptions...")
    for jd in jds:
        category = jd["category"]
        relevant = cat_map.get(category, set())
        total_relevant = len(relevant)

        if total_relevant == 0:
            print(f"  ⚠ No resumes for category: {category}, skipping")
            continue

        # Retrieve top-100
        candidates = retriever.retrieve(jd["text"], top_k=100)
        retrieved_ids = [c["resume_id"] for c in candidates]

        # Raw FAISS metrics on top-10 (use original FAISS order, before rerank)
        from app.evaluation.metrics import evaluate_query as eq
        raw = eq(relevant, retrieved_ids, total_relevant)
        for k, v in raw.items():
            raw_metrics[k].append(v)

        # Rerank and get metrics
        ranked = ranker.rerank(jd["text"], candidates, top_k=10)
        ranked_ids = [r["resume_id"] for r in ranked]
        rerank = eq(relevant, ranked_ids, total_relevant)
        for k, v in rerank.items():
            rerank_metrics[k].append(v)

        evaluated.append(jd)
        print(f"  {jd['category']:25s} raw MRR: {raw['mrr']:.4f}  →  rerank MRR: {rerank['mrr']:.4f}")

    # Print summary table
    print("\n" + "─" * 60)
    print(f"{'Metric':20s} {'Raw FAISS':12s} {'Reranked':12s} {'Change':12s}")
    print("─" * 60)
    for metric in raw_metrics:
        raw_avg = sum(raw_metrics[metric]) / max(len(raw_metrics[metric]), 1)
        rerank_avg = sum(rerank_metrics[metric]) / max(len(rerank_metrics[metric]), 1)
        change = rerank_avg - raw_avg
        print(f"{metric:20s} {raw_avg:>8.4f}    {rerank_avg:>8.4f}    {change:>+8.4f}")
    print("─" * 60)

    # Store results — iterate evaluated list, not full jds list
    if evaluated:
        db.executemany(
            "INSERT INTO evaluations (job_id, model_name, precision_at_10, recall_at_10, mrr, ndcg_at_10, precision_at_5, recall_at_5) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [(jd["id"], "reranked", rerank_metrics["precision_at_10"][i], rerank_metrics["recall_at_10"][i], rerank_metrics["mrr"][i], rerank_metrics["ndcg_at_10"][i], rerank_metrics["precision_at_5"][i], rerank_metrics["recall_at_5"][i]) for i, jd in enumerate(evaluated)],
        )
        db.commit()
    print("\nResults stored in SQLite evaluations table.")
    print("=" * 60)


if __name__ == "__main__":
    main()
