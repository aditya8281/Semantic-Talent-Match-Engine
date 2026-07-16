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


def _get_keywords(category: str) -> list[str]:
    upper_cat = category.upper()
    exact = CATEGORY_KEYWORDS.get(upper_cat)
    if exact is not None:
        return exact
    # Log warning for unrecognized categories
    logger = __import__("logging").getLogger(__name__)
    logger.warning("No keyword mapping for category '%s', falling back to SOFTWARE ENGINEER", category)
    return CATEGORY_KEYWORDS.get("SOFTWARE ENGINEER", [])


class TemplateExplainer:
    """Generates explanations using templates and skill matching. No model needed."""

    def explain(self, job_description: str, resume: dict, score: float) -> dict:
        category = resume.get("category", "")
        cleaned = resume.get("cleaned_text", "") + " " + resume.get("skills", "")
        keywords = _get_keywords(category)
        found = [kw for kw in keywords if kw in cleaned]

        # Check what's missing
        missing = [kw for kw in keywords if kw not in cleaned]

        # Determine strength level
        ratio = len(found) / max(len(keywords), 1)

        if score >= 0.8:
            explanation = (
                f"Candidate demonstrates strong {category.lower()} experience. "
                f"Matches {len(found)} of {len(keywords)} key skill areas."
            )
        elif score >= 0.5:
            explanation = (
                f"Candidate has relevant {category.lower()} background with some gaps. "
                f"Matches {len(found)} of {len(keywords)} key skill areas."
            )
        else:
            explanation = (
                f"Candidate shows limited alignment with {category.lower()} requirements. "
                f"Matches only {len(found)} of {len(keywords)} key skill areas."
            )

        if missing:
            explanation += f" Missing: {', '.join(missing[:3])}."

        return {
            "explanation": explanation,
            "key_strengths": found[:5],
            "key_gaps": missing[:3],
        }
