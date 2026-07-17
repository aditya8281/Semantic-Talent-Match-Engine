import logging
import re

logger = logging.getLogger(__name__)

# Skill keyword groups per category (simplified taxonomy)
CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "DATA SCIENCE": ["python", "machine learning", "statistics", "pandas", "scikit-learn", "sql", "deep learning", "tensorflow", "data visualization", "nlp"],
    "WEB DEVELOPER": ["javascript", "html", "css", "react", "angular", "node.js", "typescript", "rest api", "responsive design"],
    "SOFTWARE ENGINEER": ["python", "java", "c++", "algorithms", "data structures", "system design", "git", "ci/cd", "rest api"],
    "MACHINE LEARNING ENGINEER": ["python", "tensorflow", "pytorch", "mlops", "docker", "model deployment", "scikit-learn", "sql", "aws"],
    "DEVOPS ENGINEER": ["docker", "kubernetes", "terraform", "ci/cd", "aws", "linux", "ansible", "prometheus", "grafana"],
    "DATA ANALYST": ["sql", "excel", "tableau", "power bi", "python", "statistics", "data visualization", "r"],
    "SECURITY ENGINEER": ["penetration testing", "vulnerability assessment", "security", "siem", "incident response", "network security", "compliance"],
    "BACKEND DEVELOPER": ["python", "java", "go", "node.js", "api design", "postgresql", "docker", "redis", "authentication"],
    "FRONTEND DEVELOPER": ["react", "typescript", "javascript", "css", "html", "next.js", "tailwind", "responsive design", "accessibility"],
    "FULL STACK DEVELOPER": ["react", "node.js", "python", "javascript", "postgresql", "rest api", "docker", "aws", "git", "typescript"],
}

# Additional domain skill terms detected from JD text (not category-specific)
DOMAIN_SKILLS: set[str] = {
    "agile", "scrum", "jira", "git", "docker", "kubernetes", "aws", "gcp", "azure",
    "ci/cd", "jenkins", "github actions", "linux", "rest", "graphql", "grpc",
    "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "kafka", "rabbitmq",
    "react", "angular", "vue", "svelte", "next.js", "node.js", "django", "flask",
    "fastapi", "spring", "express", "tailwind", "bootstrap", "typescript",
    "tensorflow", "pytorch", "keras", "scikit-learn", "pandas", "numpy",
    "tableau", "power bi", "looker", "excel",
    # Programming languages
    "python", "java", "c++", "c#", "ruby", "php", "go", "rust", "swift", "kotlin",
    "sql", "r", "matlab", "scala", "perl", "shell", "bash", "html", "css",
    # Cloud / infra
    "terraform", "ansible", "prometheus", "grafana", "jenkins",
    # Data / ML
    "nlp", "computer vision", "deep learning", "data visualization",
}


def _get_keywords(category: str) -> list[str]:
    upper_cat = category.upper()
    exact = CATEGORY_KEYWORDS.get(upper_cat)
    if exact is not None:
        return exact
    logger.debug("No keyword mapping for category '%s', falling back to SOFTWARE ENGINEER", category)
    return CATEGORY_KEYWORDS.get("SOFTWARE ENGINEER", [])


def _extract_jd_skills(job_description: str) -> list[str]:
    """Extract known skill terms present in a job description text."""
    lower = job_description.lower()
    found: list[str] = []
    # Check multi-word skills first
    multi_word = [s for s in DOMAIN_SKILLS if " " in s]
    for skill in sorted(multi_word, key=len, reverse=True):
        if skill in lower:
            found.append(skill)
            lower = lower.replace(skill, "", 1)
    # Check single-word skills
    single_word = [s for s in DOMAIN_SKILLS if " " not in s]
    for skill in single_word:
        if re.search(rf"\b{re.escape(skill)}\b", lower):
            found.append(skill)
    return found


class TemplateExplainer:
    """Generates explanations using templates and skill matching.

    Compares job description skills against resume skills for specific,
    contextual explanations — no LLM required.
    """

    def explain(self, job_description: str, resume: dict, score: float) -> dict:
        category = resume.get("category", "")
        skills_text = resume.get("skills", "") or ""
        cleaned_text = resume.get("cleaned_text", "") or ""
        resume_corpus = cleaned_text + " " + skills_text
        resume_corpus_lower = resume_corpus.lower()

        # ── Skills from JD text ─────────────────────────────────
        jd_skills = _extract_jd_skills(job_description)

        # ── Category keywords ───────────────────────────────────
        cat_keywords = _get_keywords(category)
        cat_found = [kw for kw in cat_keywords if kw in resume_corpus_lower]
        cat_missing = [kw for kw in cat_keywords if kw not in resume_corpus_lower]

        # ── JD-specific skills found in resume ──────────────────
        jd_matched = [s for s in jd_skills if s in resume_corpus_lower]
        jd_missing = [s for s in jd_skills if s not in resume_corpus_lower]

        # Deduplicate: combine category + JD skills
        strengths_set: list[str] = []
        seen: set[str] = set()
        for s in cat_found + jd_matched:
            if s not in seen:
                strengths_set.append(s)
                seen.add(s)

        gaps_set: list[str] = []
        seen_gaps: set[str] = set()
        for s in cat_missing + jd_missing:
            if s not in seen_gaps:
                gaps_set.append(s)
                seen_gaps.add(s)

        total_jd = len(jd_skills) if jd_skills else len(cat_keywords)
        matched_count = len(jd_matched) if jd_skills else len(cat_found)

        # ── Generate natural explanation ────────────────────────
        if score >= 0.8:
            base = (
                f"Strong {category.lower()} candidate. "
                f"Hits {matched_count}/{total_jd} skill requirements."
            )
            if jd_matched:
                base += f" Key strengths include {', '.join(jd_matched[:4])}."
        elif score >= 0.5:
            base = (
                f"Relevant {category.lower()} background with skill gaps. "
                f"Matches {matched_count}/{total_jd} required skills."
            )
            if jd_matched:
                base += f" Strongest in {', '.join(jd_matched[:3])}."
            if jd_missing:
                base += f" Lacks {', '.join(jd_missing[:3])}."
        else:
            base = (
                f"Limited alignment with {category.lower()} role. "
                f"Only {matched_count}/{total_jd} required skills present."
            )
            if jd_missing:
                base += f" Missing {', '.join(jd_missing[:4])}."

        # Append experience/education context
        exp_text = (resume.get("experience") or "")[:120]
        edu_text = (resume.get("education") or "")[:80]
        if exp_text:
            base += f" Experience: {exp_text}."
        if edu_text:
            base += f" Education: {edu_text}."

        return {
            "explanation": base,
            "key_strengths": strengths_set[:6],
            "key_gaps": gaps_set[:4],
        }
