"""
Resume Retriever: multi-strategy retrieval with JD analysis and hybrid search.

Pipelines:
  1. JD Intent Analysis → enriched query + pre-filtering hints
  2. Dense search (FAISS) on enriched query
  3. Optional sparse search (BM25) for hybrid RRF fusion
  4. Optional section-aware chunk aggregation
  5. Enrich results with SQLite metadata
"""

import logging
from typing import Optional

from app.embedding.encoder import TextEncoder
from app.embedding.index import FAISSIndex
from app.analysis.jd_analyzer import JDAnalyzer
from app.retrieval.bm25 import BM25Index, reciprocal_rank_fusion
from app.models.database import get_db

logger = logging.getLogger(__name__)


class ResumeRetriever:
    """Retrieve top-K resume candidates using multi-strategy retrieval."""

    def __init__(
        self,
        encoder: TextEncoder,
        dense_index: FAISSIndex,
        bm25_index: Optional[BM25Index] = None,
        section_index: Optional[FAISSIndex] = None,
        use_hybrid: bool = True,
        rrf_k: int = 60,
    ):
        self.encoder = encoder
        self.dense_index = dense_index
        self.bm25_index = bm25_index
        self.section_index = section_index
        self.use_hybrid = use_hybrid
        self.rrf_k = rrf_k

    def retrieve(
        self,
        job_description: str,
        top_k: int = 100,
    ) -> list[dict]:
        """
        Full retrieval pipeline: JD analysis → hybrid search → enrich.

        Args:
            job_description: Raw JD text.
            top_k: Target number of candidates.

        Returns:
            List of enriched candidate dicts with metadata + JD analysis signals.
        """
        # 1. Analyze JD for intent signals
        jd_analysis = JDAnalyzer.analyze(job_description)
        query_context = jd_analysis.get("query_context", job_description)

        logger.debug(
            "JD analysis: category=%s seniority=%s years=%s",
            jd_analysis.get("target_category"),
            jd_analysis.get("seniority"),
            jd_analysis.get("required_years"),
        )

        # 2. Encode enriched query
        query_vec = self.encoder.encode_query(query_context)

        # 3. Dense search (always)
        dense_results = self.dense_index.search(query_vec, top_k * 2)

        # 4. Optional hybrid: BM25 + RRF fusion
        if self.use_hybrid and self.bm25_index and self.bm25_index.is_built:
            sparse_results = self.bm25_index.search(query_context, top_k * 2)
            fused = reciprocal_rank_fusion(
                dense_results, sparse_results, top_k=top_k * 2, k=self.rrf_k
            )
            results = fused
        else:
            results = dense_results

        # 5. Optional section-aware aggregation
        if self.section_index:
            # Section-aware: also search section index and merge
            section_results = self.section_index.search(query_vec, top_k * 2)
            # Each section result has ID format "resume_id::section"
            # Aggregate chunks back to resume-level scores
            section_scores: dict[str, float] = {}
            from app.embedding.chunker import SECTION_WEIGHTS
            for sec_id, sec_score in section_results:
                rid = sec_id.split("::")[0]
                # Weight by section importance
                section_name = sec_id.split("::")[1] if "::" in sec_id else "full"
                weight = SECTION_WEIGHTS.get(section_name, 0.05)
                section_scores[rid] = section_scores.get(rid, 0.0) + sec_score * weight

            # RRF-fuse dense + section results
            section_list = sorted(section_scores.items(), key=lambda x: x[1], reverse=True)
            results = reciprocal_rank_fusion(
                results, section_list, top_k=top_k * 2, k=self.rrf_k
            )

        # 6. Enrich with metadata
        enriched = self._enrich(results[:top_k])

        # 7. Attach JD analysis signals to each result
        for c in enriched:
            c["_jd_analysis"] = {
                "target_category": jd_analysis.get("target_category"),
                "seniority": jd_analysis.get("seniority"),
                "required_years": jd_analysis.get("required_years"),
                "required_skills": jd_analysis.get("required_skills"),
                "preferred_skills": jd_analysis.get("preferred_skills"),
            }

        return enriched

    def _enrich(self, results: list[tuple[str, float]]) -> list[dict]:
        """Enrich results with metadata from SQLite."""
        if not results:
            return []
        db = get_db()
        ids = [r[0] for r in results]
        placeholders = ",".join("?" for _ in ids)
        rows = db.execute(
            f"SELECT id, category, skills, education, experience, certifications, projects, cleaned_text FROM resumes WHERE id IN ({placeholders})",
            ids,  # parameterized — ? placeholders match this list safely
        ).fetchall()
        row_map = {row["id"]: row for row in rows}
        enriched = []
        for rid, score in results:
            row = row_map.get(rid)
            if row is None:
                continue
            enriched.append({
                "resume_id": rid,
                "category": row["category"],
                "score": score,
                "skills": row["skills"] or "",
                "education": row["education"] or "",
                "experience": row["experience"] or "",
                "cleaned_text": row["cleaned_text"] or "",
            })
        return enriched
