"""
ResumeRanker: composite scoring via five independent judges.

Replaces the old regex-based skill matching + hand-crafted weight formula
with a multi-judge system that mimics recruiter evaluation:

  Judge 1 — Semantic Similarity (40%) — whole-document embedding + CE
  Judge 2 — Skills via Ontology (25%)   — hierarchical skill coverage
  Judge 3 — Experience Relevance (15%)  — research, action verbs, domain alignment
  Judge 4 — Education (10%)            — degree level, tier-1 detection
  Judge 5 — Project Relevance (10%)    — project domain vs JD domain

Each judge returns score + evidence. The composite is a weighted sum.
"""

import logging
from typing import Any

from app.judges import (
    semantic_judge,
    skill_judge,
    experience_judge,
    education_judge,
    project_judge,
    composite_score,
    collect_evidence,
)
from app.enrichment.enricher import ResumeEnricher
from app.models.database import get_db

logger = logging.getLogger(__name__)


# ── Pre-computed seniority map (infer, not hardcoded) ──────────────
SENIORITY_ORDER = ["entry", "mid", "senior", "principal"]


class ResumeRanker:
    """Rerank candidates using five-judge composite scoring."""

    def __init__(self, scorer=None, encoder=None):
        """
        Args:
            scorer: BatchedCEScorer or CrossEncoderScorer instance.
            encoder: TextEncoder instance (for semantic judge).
        """
        self.scorer = scorer
        self.encoder = encoder
        self._enricher = ResumeEnricher()

    def rerank(
        self,
        job_description: str,
        candidates: list[dict],
        top_k: int = 10,
    ) -> list[dict]:
        """
        Score all candidates with five judges, sort, return top_k.

        Each candidate dict from the retriever includes:
            resume_id, category, skills, education, experience,
            cleaned_text, _jd_analysis

        Returns sorted candidates with 'score', 'rank', and optional
        '_judge_details' for internal use.
        """
        if not candidates:
            return []

        # Enrich JD once (shared across all candidates)
        jd_enrichment = ResumeEnricher.enrich_jd(job_description, self._enricher)

        # Parse JD for education/experience signals
        jd_analysis = candidates[0].get("_jd_analysis", {}) if candidates else {}

        for c in candidates:
            resume_text = c.get("cleaned_text", "")
            resume_id = c.get("resume_id", "")

            # Load or compute enrichment for this resume
            db = get_db()
            enrichment = ResumeEnricher.load_from_db(db, resume_id)
            if enrichment is None:
                # Enrich on the fly if not pre-computed
                enrichment = self._enricher.enrich(resume_text)
                ResumeEnricher.merge_into_db(db, resume_id, enrichment)

            # Simple resume parsing (inline — matches what parser.py does)
            parsed = self._quick_parse(resume_text, c)

            # ── Run all 5 judges ───────────────────────────────────
            sem = semantic_judge(job_description, resume_text, self.encoder, self.scorer)
            skl = skill_judge(jd_enrichment, enrichment)
            exp = experience_judge(jd_enrichment, resume_text, parsed)
            edu = education_judge(job_description, parsed)
            proj = project_judge(jd_enrichment, resume_text, parsed)

            judge_results = [sem, skl, exp, edu, proj]

            # Compute composite
            final_score, enriched = composite_score(judge_results)

            # Collect evidence for explanation
            evidence = collect_evidence(enriched, resume_text)

            c["score"] = final_score
            c["_judge_details"] = enriched
            c["_evidence"] = evidence
            c["_jd_enrichment"] = jd_enrichment
            c["experience_years"] = parsed.get("experience_years")

        # Sort by composite score descending
        candidates.sort(key=lambda x: x["score"], reverse=True)

        for i, c in enumerate(candidates[:top_k]):
            c["rank"] = i + 1

        # Strip internal fields before returning
        result = []
        for c in candidates[:top_k]:
            clean = {k: v for k, v in c.items() if not k.startswith("_")}
            result.append(clean)

        return result

    @staticmethod
    def _quick_parse(resume_text: str, candidate: dict) -> dict:
        """Lightweight parse — extracts experience years, education level, sections."""
        result: dict[str, Any] = {"sections": {}, "experience_years": None, "education": None}

        # Use the candidate's structured fields if available
        edu = candidate.get("education", "")
        exp = candidate.get("experience", "")
        skills = candidate.get("skills", "")

        result["education"] = edu
        result["sections"]["education"] = edu
        result["sections"]["experience"] = exp
        result["sections"]["skills"] = skills

        # Extract experience years
        import re
        exp_patterns = [
            r"(\d+)\s*\+\s*years?\s+of\s+experience",
            r"(\d+)\s*years?\s+of\s+experience",
            r"(\d+)\s*\+\s*years?\s+experience",
        ]
        for pat in exp_patterns:
            matches = re.findall(pat, resume_text, re.IGNORECASE)
            if matches:
                result["experience_years"] = float(max(int(m) for m in matches))
                break

        # Try project section extraction
        import re as re2
        proj_match = re2.search(
            r"(?:projects?|side\s*projects?|open\s+source)[:\n]+(.+?)(?:\n\n|\n(?:education|experience|skills)\b)",
            resume_text,
            re2.IGNORECASE | re2.DOTALL,
        )
        if proj_match:
            result["sections"]["projects"] = proj_match.group(1)

        return result
