"""
ResumeRanker: enhanced composite scoring for candidate reranking.

Composite score components:
  - Cross-encoder similarity (0.40)
  - Skill match ratio with required/preferred weighting (0.25)
  - Category alignment (0.15)
  - Experience years vs JD requirements (0.10)
  - Seniority level match (0.10)

Uses JD analysis signals from the retriever to differentiate between
required and preferred skills, and to score level/domain fit.
"""

import logging
import re
from typing import Optional

from app.reranking.cross_encoder import CrossEncoderScorer
from app.reranking.batched_ce import BatchedCEScorer
from app.analysis.skill_matcher import SkillMatcher

logger = logging.getLogger(__name__)


# Seniority levels ordered by seniority (for scoring proximity)
SENIORITY_ORDER = ["entry", "mid", "senior", "principal"]


class ResumeRanker:
    """Rerank candidates using cross-encoder + skill + context composite."""

    def __init__(self, scorer: CrossEncoderScorer | BatchedCEScorer):
        self.scorer = scorer

    def rerank(
        self,
        job_description: str,
        candidates: list[dict],
        top_k: int = 10,
    ) -> list[dict]:
        """
        Score all (JD, resume) pairs with enhanced composite, sort, return top_k.

        Each candidate dict may include '_jd_analysis' from the retriever
        for context-aware scoring.

        Args:
            job_description: Raw job description text.
            candidates: List of candidate dicts from retriever.
            top_k: Max results to return.

        Returns:
            Sorted list of candidate dicts with 'score', 'rank', and debug fields.
        """
        if not candidates:
            return []

        # Extract JD analysis from first candidate (all share the same source)
        jd_analysis = candidates[0].get("_jd_analysis", {}) if candidates else {}
        target_cat = jd_analysis.get("target_category")
        jd_seniority = jd_analysis.get("seniority", "mid")
        jd_required_years = jd_analysis.get("required_years")
        jd_required_skills = set(s.lower() for s in jd_analysis.get("required_skills", []))
        jd_preferred_skills = set(s.lower() for s in jd_analysis.get("preferred_skills", []))

        # Full skill set from JD
        jd_skills_all = set(
            s.lower()
            for s in SkillMatcher._extract_skills(job_description)
        )

        # If JD analysis didn't split skills, derive required from all
        if not jd_required_skills and jd_skills_all:
            jd_required_skills = jd_skills_all

        # Cross-encoder scores for all pairs
        pairs = [(job_description, c["cleaned_text"]) for c in candidates]
        ce_scores = self.scorer.score_pairs(pairs)

        # Graceful degradation: if CE returns all zeros (circuit breaker open
        # or model failure), redistribute CE weight across other components.
        using_fallback = all(s < 0.001 for s in ce_scores) and len(ce_scores) > 0
        if using_fallback:
            logger.warning("CE scores all near-zero — using fallback scoring (skill+category+exp)")

        for c, ce_score in zip(candidates, ce_scores):
            resume_text = c.get("cleaned_text", "")
            resume_skills = SkillMatcher._extract_skills(resume_text)
            resume_set = set(s.lower() for s in resume_skills)
            cat = (c.get("category") or "").upper()

            # --- Skill match (weighted: required 2× preferred) ---
            required_matched = sum(1 for s in jd_required_skills if s in resume_set)
            preferred_matched = sum(1 for s in jd_preferred_skills if s in resume_set)
            required_total = max(len(jd_required_skills), 1)
            preferred_total = max(len(jd_preferred_skills), 1)

            # Required skills get double weight
            required_score = required_matched / required_total
            preferred_score = preferred_matched / preferred_total if preferred_total > 1 else 0.5
            skill_composite = 0.67 * required_score + 0.33 * preferred_score

            # --- Category alignment ---
            cat_score = 1.0 if target_cat and cat == target_cat else 0.0
            if not target_cat:
                cat_score = 0.5  # neutral if JD didn't match a category

            # --- Experience years ---
            exp_years = self._extract_experience_years(resume_text)
            if jd_required_years and exp_years:
                # Score: how well candidate meets the requirement
                exp_ratio = exp_years / max(jd_required_years, 1)
                exp_score = min(exp_ratio, 2.0) / 2.0  # capped at 2x (score=1.0)
            elif exp_years:
                # No explicit JD requirement — normalize against 15yr ceiling
                exp_score = min(exp_years / 15.0, 1.0)
            else:
                exp_score = 0.3  # unknown

            # --- Seniority alignment ---
            # Infer candidate seniority from experience years
            cand_seniority = self._infer_seniority(exp_years) if exp_years else "mid"
            seniority_score = self._seniority_match_score(jd_seniority, cand_seniority)

            # --- Composite (with graceful CE fallback) ---
            if using_fallback:
                # CE is down — redistribute its weight across remaining factors
                composite = (
                    0.35 * skill_composite
                    + 0.25 * cat_score
                    + 0.20 * exp_score
                    + 0.20 * seniority_score
                )
            else:
                composite = (
                    0.40 * ce_score
                    + 0.25 * skill_composite
                    + 0.15 * cat_score
                    + 0.10 * exp_score
                    + 0.10 * seniority_score
                )

            c["score"] = round(composite, 4)
            c["_ce_score"] = round(ce_score, 4)
            c["_skill_composite"] = round(skill_composite, 4)
            c["_exp_score"] = round(exp_score, 4)
            c["_seniority_score"] = round(seniority_score, 4)
            c["experience_years"] = exp_years

        candidates.sort(key=lambda x: x["score"], reverse=True)

        for i, c in enumerate(candidates[:top_k]):
            c["rank"] = i + 1

        # Strip internal debug fields before returning
        result = []
        for c in candidates[:top_k]:
            clean = {k: v for k, v in c.items() if not k.startswith("_")}
            result.append(clean)

        return result

    @staticmethod
    def _extract_experience_years(text: str) -> Optional[float]:
        """Lightweight experience extraction from resume text."""
        patterns = [
            r"(\d+)\s*\+\s*years?\s+of\s+experience",
            r"(\d+)\s*years?\s+of\s+experience",
            r"(\d+)\s*\+\s*years?\s+experience",
            r"(\d+)\s*years?\s+experience",
        ]
        for pat in patterns:
            matches = re.findall(pat, text, re.IGNORECASE)
            if matches:
                return float(max(int(m) for m in matches))

        from app.analysis.parser import ResumeParser
        parsed = ResumeParser.parse(text)
        return parsed.get("experience_years")

    @staticmethod
    def _infer_seniority(exp_years: float) -> str:
        """Infer seniority level from experience years."""
        if exp_years >= 10:
            return "principal"
        elif exp_years >= 5:
            return "senior"
        elif exp_years >= 2:
            return "mid"
        return "entry"

    @staticmethod
    def _seniority_match_score(jd_level: str, cand_level: str) -> float:
        """
        Score seniority alignment.

        Exact match = 1.0, 1-off = 0.6, 2-off = 0.3, 3-off = 0.1.
        """
        if jd_level not in SENIORITY_ORDER or cand_level not in SENIORITY_ORDER:
            return 0.5
        diff = abs(SENIORITY_ORDER.index(jd_level) - SENIORITY_ORDER.index(cand_level))
        return {0: 1.0, 1: 0.6, 2: 0.3, 3: 0.1}.get(diff, 0.5)
