"""
JD Analyzer: extracts intent signals from a job description before retrieval.

Produces structured metadata:
  - target_category: best-guess job category (DATA SCIENCE, DEVOPS, ...)
  - seniority: entry / mid / senior / lead
  - required_years: max "X+ years" mentioned
  - required_skills: skills explicitly listed as required
  - nice_to_have_skills: skills listed as "plus" or "preferred"
  - query_context: enriched query text for better embedding

This enables pre-filtering and score boosting in the retrieval/ranking stages.
"""

import re
import logging

from app.enrichment.enricher import ResumeEnricher

logger = logging.getLogger(__name__)

# Category keyword signatures — matched against JD text
CATEGORY_SIGNATURES: list[tuple[str, list[str]]] = [
    ("DATA SCIENCE", ["data scientist", "data science", "machine learning", "statistical modeling"]),
    ("MACHINE LEARNING ENGINEER", ["ml engineer", "machine learning engineer", "mlops", "model deployment"]),
    ("DATA ANALYST", ["data analyst", "business intelligence", "analytics", "tableau", "power bi"]),
    ("DATA ENGINEER", ["data engineer", "etl", "data pipeline", "data warehousing", "spark"]),
    ("DEVOPS ENGINEER", ["devops", "site reliability", "sre", "infrastructure", "ci/cd"]),
    ("BACKEND DEVELOPER", ["backend", "back-end", "server-side", "api developer"]),
    ("FRONTEND DEVELOPER", ["frontend", "front-end", "ui developer", "css", "react developer"]),
    ("FULL STACK DEVELOPER", ["full stack", "full-stack", "fullstack"]),
    ("WEB DEVELOPER", ["web developer", "front end", "html", "css", "javascript"]),
    ("SOFTWARE ENGINEER", ["software engineer", "software developer", "application developer"]),
    ("SECURITY ENGINEER", ["security engineer", "cybersecurity", "penetration testing", "infosec"]),
    ("CLOUD ARCHITECT", ["cloud architect", "cloud engineer", "aws architect", "gcp"]),
    ("PRODUCT MANAGER", ["product manager", "product owner", "product management"]),
    ("PROJECT MANAGER", ["project manager", "project management", "scrum master"]),
    ("UX DESIGNER", ["ux designer", "user experience", "ui/ux", "interaction design"]),
    ("MOBILE DEVELOPER", ["mobile developer", "ios developer", "android developer", "react native"]),
    ("QA ENGINEER", ["qa engineer", "test engineer", "quality assurance", "automation tester"]),
    ("SYSTEMS ADMINISTRATOR", ["systems administrator", "sysadmin", "system admin"]),
    ("DATABASE ADMINISTRATOR", ["database administrator", "dba", "database admin"]),
    ("NETWORK ENGINEER", ["network engineer", "network admin", "ccnp", "ccna"]),
]

SENIORITY_PATTERNS = [
    (r"\b(principal|staff|fellow|distinguished)\b", "principal"),
    (r"\b(senior|sr\.?|lead|head of)\b", "senior"),
    (r"\b(mid[\s-]?level|midlevel|intermediate)\b", "mid"),
    (r"\b(junior|jr\.?|entry[\s-]?level|graduate|associate)\b", "entry"),
]

EXPERIENCE_YEAR_PATTERNS = [
    r"(\d+)\s*\+\s*years?\s+of\s+(experience|hands-on)",
    r"(\d+)\s*[-–to]+\s*(\d+)\s*years?\s+of\s+experience",
    r"(\d+)\s*\+\s*years?\s+experience",
    r"minimum\s+of\s+(\d+)\s*years?",
    r"at\s+least\s+(\d+)\s*years?",
]

PREFERRED_PATTERNS = [
    r"(nice to have|preferred|a plus|desirable|bonus)[:\s]+([^.]*)",
    r"(nice-to-have|preferred qualifications)[:\s]+([^.]*)",
]


class JDAnalyzer:
    """Extract structured signals from a job description."""

    @staticmethod
    def analyze(jd_text: str) -> dict:
        """
        Analyze a job description and return structured intent signals.

        Returns:
            {
                "target_category": str | None,  # best-guess category
                "category_scores": dict[str, float],  # all category match scores
                "seniority": str | None,  # entry / mid / senior / principal
                "required_years": int | None,  # max years explicitly required
                "required_skills": list[str],  # detected in JD
                "preferred_skills": list[str],  # from "nice to have" clauses
                "query_context": str,  # enriched query for embedding
            }
        """
        lower = jd_text.lower()

        category_scores = JDAnalyzer._match_categories(lower)
        target = max(category_scores, key=lambda c: category_scores[c]) if category_scores else None
        # Only use if score > 0
        target = target if target and category_scores.get(target, 0) > 0 else None

        seniority = JDAnalyzer._extract_seniority(lower)
        required_years = JDAnalyzer._extract_experience_years(lower)

        all_skills = ResumeEnricher.enrich_jd(jd_text).get("skills", [])
        required_skills = JDAnalyzer._split_required_preferred(lower, all_skills)
        preferred_skills = required_skills.get("preferred", [])
        required_skills_list = required_skills.get("required", all_skills)

        # Build enriched query context: if we know the category, prefix it
        query_context = jd_text
        if target:
            # Prepend category signal so embedding focuses on relevant semantic space
            query_context = f"{target.replace('_', ' ')} role. {jd_text}"

        return {
            "target_category": target,
            "category_scores": category_scores,
            "seniority": seniority,
            "required_years": required_years,
            "required_skills": required_skills_list[:20],
            "preferred_skills": preferred_skills[:10],
            "query_context": query_context,
        }

    @staticmethod
    def _match_categories(lower: str) -> dict[str, int]:
        """Score each category by how many signature keywords appear in the JD."""
        scores: dict[str, int] = {}
        for cat, sigs in CATEGORY_SIGNATURES:
            score = sum(1 for s in sigs if s in lower)
            if score > 0:
                scores[cat] = score
        return scores

    @staticmethod
    def _extract_seniority(lower: str) -> str | None:
        """Detect seniority level from JD text. Returns highest detected."""
        for pattern, level in SENIORITY_PATTERNS:
            if re.search(pattern, lower, re.IGNORECASE):
                return level
        # Default to mid if no clear signal
        return "mid"

    @staticmethod
    def _extract_experience_years(lower: str) -> int | None:
        """Extract max years of experience mentioned in the JD."""
        max_years = 0
        for pat in EXPERIENCE_YEAR_PATTERNS:
            matches = re.findall(pat, lower, re.IGNORECASE)
            for m in matches:
                if isinstance(m, tuple):
                    years = max(int(x) for x in m if x.isdigit())
                else:
                    years = int(m)
                max_years = max(max_years, years)
        return max_years if max_years > 0 else None

    @staticmethod
    def _split_required_preferred(
        lower: str,
        all_skills: list[str],
    ) -> dict[str, list[str]]:
        """
        Split matched skills into 'required' and 'preferred' buckets based on
        context in the JD. Skills appearing in "nice to have" / "preferred"
        sentences go into preferred. The rest are required.
        """
        preferred_contexts = set()
        for pat in PREFERRED_PATTERNS:
            matches = re.findall(pat, lower, re.IGNORECASE)
            for m in matches:
                # m is (label, rest_of_sentence)
                sentence = m[-1].lower()
                preferred_contexts.update(sentence.split())

        preferred_set = set()
        required_list = []

        for skill in all_skills:
            sl = skill.lower()
            # Check if skill words appear in preferred context
            words = sl.split()
            in_preferred = any(w in preferred_contexts for w in words)
            if in_preferred:
                preferred_set.add(sl)
            else:
                required_list.append(skill)

        preferred_list = [s for s in all_skills if s.lower() in preferred_set]

        return {
            "required": required_list,
            "preferred": preferred_list,
        }
