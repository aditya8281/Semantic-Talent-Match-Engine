import logging
import re
from typing import Optional

from app.reranking.cross_encoder import CrossEncoderScorer
from app.analysis.skill_matcher import SkillMatcher

logger = logging.getLogger(__name__)


class ResumeRanker:
    """Rerank candidates using cross-encoder + skill match + experience composite."""

    def __init__(self, scorer: CrossEncoderScorer):
        self.scorer = scorer

    def rerank(
        self,
        job_description: str,
        candidates: list[dict],
        top_k: int = 10,
    ) -> list[dict]:
        """Score all (JD, resume) pairs, compute composite, sort, return top_k."""
        if not candidates:
            return []

        # Cross-encoder scores
        pairs = [(job_description, c["cleaned_text"]) for c in candidates]
        ce_scores = self.scorer.score_pairs(pairs)

        # Skill + experience for each candidate
        jd_skills = set(s.lower() for s in SkillMatcher._extract_skills(job_description))

        for c, ce_score in zip(candidates, ce_scores):
            resume_text = c.get("cleaned_text", "")
            resume_skills = SkillMatcher._extract_skills(resume_text)

            # Skill match ratio (exact only for search — faster, no graph depth)
            resume_set = set(s.lower() for s in resume_skills)
            matched = sum(1 for s in jd_skills if s in resume_set)
            total = len(jd_skills)
            skill_ratio = matched / max(total, 1)

            # Experience years from cleaned text
            exp_years = self._extract_experience_years(resume_text)
            exp_norm = min(exp_years / 15.0, 1.0) if exp_years else 0.3  # 15yr → 1.0, default 0.3

            # Composite: CE dominant, skill ratio as signal, experience as signal
            composite = 0.5 * ce_score + 0.3 * skill_ratio + 0.2 * exp_norm
            c["score"] = round(composite, 4)
            c["_ce_score"] = round(ce_score, 4)
            c["_skill_ratio"] = round(skill_ratio, 4)
            c["_experience_years"] = exp_years

        candidates.sort(key=lambda x: x["score"], reverse=True)

        for i, c in enumerate(candidates[:top_k]):
            c["rank"] = i + 1

        return candidates[:top_k]

    @staticmethod
    def _extract_experience_years(text: str) -> Optional[float]:
        """Lightweight experience extraction from cleaned resume text."""
        # Look for patterns like "5 years", "5+ years", "~5 years"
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

        # Fallback: date ranges in experience section
        from app.analysis.parser import ResumeParser
        parsed = ResumeParser.parse(text)
        return parsed.get("experience_years")
