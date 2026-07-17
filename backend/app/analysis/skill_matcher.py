import re
import logging
from typing import Optional

from app.analysis.skill_graph import compute_related_match, related_skill_weight

logger = logging.getLogger(__name__)

# Comprehensive universal skill taxonomy — covers all tech roles
ALL_SKILLS: list[str] = [
    # Programming languages
    "python",
    "java",
    "javascript",
    "typescript",
    "go",
    "golang",
    "rust",
    "c++",
    "c#",
    "csharp",
    "ruby",
    "php",
    "swift",
    "kotlin",
    "scala",
    "r",
    "matlab",
    "bash",
    "shell",
    "perl",
    "lua",
    "elixir",
    # Web frameworks & libraries
    "react",
    "angular",
    "vue",
    "next.js",
    "nuxt",
    "svelte",
    "node.js",
    "express",
    "django",
    "flask",
    "fastapi",
    "spring",
    "spring boot",
    "asp.net",
    "rails",
    "laravel",
    "html",
    "css",
    "tailwind",
    "bootstrap",
    "sass",
    "jquery",
    "htmx",
    "webpack",
    "vite",
    # Data science & ML
    "machine learning",
    "deep learning",
    "nlp",
    "natural language processing",
    "computer vision",
    "tensorflow",
    "pytorch",
    "pandas",
    "numpy",
    "scikit-learn",
    "langchain",
    "llm",
    "rag",
    "vector database",
    "data mining",
    "statistics",
    "data analysis",
    "data modeling",
    "feature engineering",
    "model deployment",
    "mlops",
    "data pipeline",
    # BI & visualization
    "tableau",
    "power bi",
    "looker",
    "data visualization",
    "excel",
    "google analytics",
    # Cloud platforms
    "aws",
    "amazon web services",
    "gcp",
    "google cloud",
    "azure",
    "microsoft azure",
    "cloud computing",
    "serverless",
    "lambda",
    "ec2",
    "s3",
    # DevOps & infrastructure
    "docker",
    "kubernetes",
    "k8s",
    "terraform",
    "ansible",
    "puppet",
    "chef",
    "ci/cd",
    "jenkins",
    "github actions",
    "gitlab ci",
    "argo",
    "helm",
    "prometheus",
    "grafana",
    "datadog",
    "new relic",
    "linux",
    "unix",
    # Databases
    "sql",
    "postgresql",
    "postgres",
    "mysql",
    "mongodb",
    "redis",
    "elasticsearch",
    "dynamodb",
    "cassandra",
    "sqlite",
    "bigquery",
    "redshift",
    "snowflake",
    "kafka",
    "rabbitmq",
    # API & architecture
    "rest api",
    "restful",
    "graphql",
    "grpc",
    "microservices",
    "event-driven",
    "message queue",
    "distributed systems",
    "system design",
    "software architecture",
    # Version control & tools
    "git",
    "github",
    "gitlab",
    "bitbucket",
    "jira",
    "confluence",
    "agile",
    "scrum",
    "kanban",
    "product management",
    # Security
    "cybersecurity",
    "security",
    "penetration testing",
    "vulnerability assessment",
    "incident response",
    "siem",
    "compliance",
    "authentication",
    "authorization",
    "oauth",
    "encryption",
    "network security",
    "application security",
    "devsecops",
    # Soft skills & general
    "leadership",
    "team management",
    "communication",
    "cross-functional",
    "stakeholder management",
    "problem solving",
    "critical thinking",
    "mentoring",
]


# O(1) lookup: lowercase skill → properly-cased version from ALL_SKILLS
_SKILL_CASE_MAP: dict[str, str] = {s.lower(): s for s in ALL_SKILLS}


class SkillMatcher:
    """Extracts and matches skills between resume and job description.

    Supports exact matches and graph-based related matches (e.g., "Python"
    is related to "Django" — partial credit).
    """

    SKILLS_SET: set[str] = {s.lower() for s in ALL_SKILLS}

    @staticmethod
    def _extract_skills(text: str) -> list[str]:
        """Find known skills mentioned in the text. Returns ordered by appearance."""
        lower = text.lower()
        found: list[str] = []
        seen: set[str] = set()

        for skill in SkillMatcher.SKILLS_SET:
            # Word-boundary match to avoid false positives
            pattern = re.compile(
                r"(?<![a-z])" + re.escape(skill) + r"(?![a-z])",
                re.IGNORECASE,
            )
            if pattern.search(lower):
                if skill not in seen:
                    seen.add(skill)
                    found.append(_SKILL_CASE_MAP.get(skill, skill))

        return found

    @staticmethod
    def match(
        resume_text: str,
        jd_text: str,
    ) -> tuple[list[str], list[str], list[str], Optional[list[str]]]:
        """
        Compare resume skills against JD-required skills, using skill graph.

        Returns:
            (matched_skills: skills in both JD and resume,
             gaps: skills in JD but missing from resume AND not related,
             extras: skills in resume not mentioned in JD,
             related_skills: skills in JD matched via graph relation)
        """
        jd_skills = SkillMatcher._extract_skills(jd_text)
        resume_skills = SkillMatcher._extract_skills(resume_text)

        jd_set = set(s.lower() for s in jd_skills)
        resume_set = set(s.lower() for s in resume_skills)

        # Exact matches
        matched = [s for s in jd_skills if s.lower() in resume_set]
        remaining_jd = {s.lower() for s in jd_skills if s.lower() not in {m.lower() for m in matched}}
        remaining_resume = {s.lower() for s in resume_skills if s.lower() not in {m.lower() for m in matched}}

        # Graph-based related matches on remaining skills
        related_jd, _ = compute_related_match(remaining_jd, remaining_resume)

        related_skills: list[str] = []
        for s in jd_skills:
            if s.lower() in related_jd:
                related_skills.append(s)

        # Gaps: JD skills neither exact nor related
        matched_or_related = {m.lower() for m in matched} | {r.lower() for r in related_skills}
        gaps = [s for s in jd_skills if s.lower() not in matched_or_related]

        # Extras: resume skills not in JD at all
        jd_all = set(s.lower() for s in jd_skills)
        extras = [s for s in resume_skills if s.lower() not in jd_all]

        return matched, gaps, extras, related_skills if related_skills else None

    @staticmethod
    def match_basic(
        resume_text: str,
        jd_text: str,
    ) -> tuple[list[str], list[str], list[str]]:
        """Legacy: exact-match only, no graph. Used by external consumers that expect 3-tuple."""
        jd_skills = SkillMatcher._extract_skills(jd_text)
        resume_skills = SkillMatcher._extract_skills(resume_text)

        jd_lower = set(s.lower() for s in jd_skills)
        resume_lower = set(s.lower() for s in resume_skills)

        matched = [s for s in jd_skills if s.lower() in resume_lower]
        gaps = [s for s in jd_skills if s.lower() not in resume_lower]
        extras = [s for s in resume_skills if s.lower() not in jd_lower]

        return matched, gaps, extras

    @staticmethod
    def skill_match_ratio(matched: list[str], gaps: list[str], related: Optional[list[str]] = None) -> float:
        """
        Proportion of JD-required skills that the resume covers.

        Uses graph weighting when related skills are provided:
            composite = (exact + 0.7 * related) / (exact + related + gap)
        Without related, returns exact-match ratio (legacy).
        """
        if related:
            return related_skill_weight(len(matched), len(related), len(gaps))
        total = len(matched) + len(gaps)
        return len(matched) / max(total, 1)


class SuggestionGenerator:
    """Generates actionable improvement suggestions from skill gaps."""

    @staticmethod
    def generate(
        matched: list[str],
        gaps: list[str],
        extras: list[str],
        score: float,
        related_skills: Optional[list[str]] = None,
        experience_years: Optional[float] = None,
    ) -> list[str]:
        suggestions: list[str] = []

        # Gap-based suggestions (most actionable)
        for gap in gaps[:5]:
            gap_lower = gap.lower()
            an_prefix = "n" if gap_lower[0] in "aeiou" else ""
            suggestions.append(
                f"Add a{an_prefix}{gap} experience to your resume — "
                f"the job description highlights this as an important skill."
            )

        # Related skill acknowledgment
        if related_skills:
            related_str = ", ".join(related_skills[:4])
            suggestions.append(
                f"Your resume shows related experience in {related_str} — "
                f"while not an exact match, these adjacent skills are valuable. "
                f"Consider highlighting transferable knowledge."
            )

        # Match-based reinforcement
        if matched:
            top = matched[0]
            suggestions.append(
                f"Your {top} skills align strongly with this role. "
                f"Make sure they're prominently featured in your resume summary."
            )

        # Experience-based suggestion
        if experience_years is not None and experience_years > 0:
            exp_int = int(experience_years)
            if experience_years >= 10:
                suggestions.append(
                    f"Your {exp_int}+ years of experience is a strong asset — "
                    f"lead with senior-level accomplishments and mentoring examples."
                )
            elif experience_years >= 5:
                suggestions.append(
                    f"With {experience_years} years of experience, you have solid "
                    f"foundation — emphasize leadership and impact rather than just duties."
                )
            elif experience_years >= 2:
                suggestions.append(
                    f"Your {experience_years} years of experience shows growth trajectory — "
                    f"highlight concrete achievements and quantifiable results."
                )
            else:
                exp_str = str(experience_years) if experience_years != int(experience_years) else str(int(experience_years))
                yr_label = "years" if experience_years >= 1 else "year"
                suggestions.append(
                    f"You have {exp_str} {yr_label} of experience — "
                    f"emphasize transferable skills and eagerness to learn."
                )

        # Extra skills that are unique to the resume but not in JD
        rel_extras = [s for s in extras if s.lower() not in {g.lower() for g in gaps}]
        if rel_extras:
            extras_str = ", ".join(rel_extras[:3])
            suggestions.append(
                f"You also have experience with {extras_str} — "
                f"consider whether to feature these or tailor them to the role."
            )

        # General strategy by score band
        if score >= 0.8:
            suggestions.append(
                "Strong overall match! In the interview, emphasize your experience "
                "in the matched skill areas with concrete examples."
            )
        elif score >= 0.5:
            suggestions.append(
                "Decent alignment with room to improve. Focus on filling the identified "
                "skill gaps — online courses, certifications, or side projects can help."
            )
        else:
            suggestions.append(
                "Limited alignment with this specific role. Consider whether this is the "
                "right target role, or look for positions that better match your profile."
            )

        return suggestions
