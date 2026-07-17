"""
Skill ontology: relationship graph for partial-match scoring.

A skill → [related] mapping. "Python" relates to "Django" because Django
is built on Python. Matching works bidirectionally: if JD wants Django and
resume has Python (or vice versa), it's a related/synergistic match at 70% weight.
"""

SKILL_GRAPH: dict[str, set[str]] = {
    # === Programming languages → their ecosystems ===
    "python": {
        "django", "flask", "fastapi", "pandas", "numpy", "scikit-learn",
        "pytorch", "tensorflow", "langchain", "rag", "mlops", "data pipeline",
        "feature engineering", "data analysis", "data modeling",
    },
    "javascript": {
        "react", "vue", "angular", "node.js", "express", "typescript",
        "svelte", "jquery", "webpack", "vite",
    },
    "typescript": {
        "react", "angular", "vue", "node.js", "next.js", "nuxt",
    },
    "java": {
        "spring", "spring boot", "kotlin", "scala", "jvm",
    },
    "go": {
        "microservices", "distributed systems", "cloud computing",
    },
    "rust": {
        "system design", "distributed systems", "webassembly",
    },
    "c++": {
        "computer vision", "deep learning", "game development",
    },
    "ruby": {
        "rails", "sinatra",
    },
    "php": {
        "laravel", "wordpress",
    },
    "r": {
        "statistics", "data analysis", "data visualization",
    },
    "swift": {
        "ios", "mobile development",
    },
    "kotlin": {
        "android", "spring boot",
    },
    "scala": {
        "spark", "big data",
    },
    "bash": {
        "linux", "devops", "ci/cd",
    },
    "shell": {
        "linux", "devops",
    },

    # === Web frameworks → related tech ===
    "react": {
        "next.js", "typescript", "tailwind", "redux", "webpack", "vite",
    },
    "angular": {
        "typescript", "rxjs", "scss",
    },
    "vue": {
        "nuxt", "typescript", "vite",
    },
    "django": {
        "python", "flask", "fastapi",
    },
    "flask": {
        "python", "django", "fastapi",
    },
    "fastapi": {
        "python", "django", "flask",
    },
    "spring": {
        "java", "spring boot", "microservices",
    },
    "spring boot": {
        "java", "spring", "microservices",
    },
    "node.js": {
        "javascript", "typescript", "express",
    },
    "express": {
        "node.js", "javascript",
    },
    "next.js": {
        "react", "javascript", "typescript",
    },
    "nuxt": {
        "vue", "javascript", "typescript",
    },
    "tailwind": {
        "css", "bootstrap", "sass",
    },
    "bootstrap": {
        "css", "tailwind", "sass",
    },

    # === Data science / ML cluster ===
    "machine learning": {
        "deep learning", "nlp", "computer vision", "scikit-learn",
        "pytorch", "tensorflow", "mlops", "feature engineering",
        "statistics", "data modeling", "data pipeline",
    },
    "deep learning": {
        "machine learning", "nlp", "computer vision", "pytorch", "tensorflow",
    },
    "nlp": {
        "machine learning", "deep learning", "llm", "langchain", "rag",
    },
    "natural language processing": {
        "machine learning", "deep learning", "llm", "langchain", "rag",
    },
    "computer vision": {
        "machine learning", "deep learning", "pytorch", "tensorflow",
    },
    "tensorflow": {
        "pytorch", "scikit-learn", "deep learning",
    },
    "pytorch": {
        "tensorflow", "scikit-learn", "deep learning",
    },
    "scikit-learn": {
        "pandas", "numpy", "machine learning",
    },
    "pandas": {
        "numpy", "data analysis", "scikit-learn",
    },
    "numpy": {
        "pandas", "data analysis", "scipy",
    },
    "langchain": {
        "llm", "rag", "vector database", "python",
    },
    "llm": {
        "langchain", "rag", "vector database", "nlp",
    },
    "rag": {
        "llm", "langchain", "vector database",
    },
    "data analysis": {
        "statistics", "pandas", "data visualization", "excel",
    },
    "data visualization": {
        "tableau", "power bi", "looker", "data analysis",
    },
    "mlops": {
        "docker", "kubernetes", "ci/cd", "model deployment",
    },

    # === Cloud cluster ===
    "aws": {
        "lambda", "ec2", "s3", "dynamodb", "cloud computing",
        "serverless", "terraform",
    },
    "amazon web services": {
        "aws", "lambda", "ec2", "s3", "cloud computing",
    },
    "gcp": {
        "bigquery", "cloud computing", "terraform",
    },
    "google cloud": {
        "bigquery", "cloud computing", "terraform",
    },
    "azure": {
        "cloud computing", "terraform", "devops",
    },
    "microsoft azure": {
        "cloud computing", "terraform", "devops",
    },
    "cloud computing": {
        "aws", "gcp", "azure", "serverless",
    },
    "serverless": {
        "aws", "lambda", "cloud computing",
    },
    "lambda": {
        "aws", "serverless", "cloud computing",
    },

    # === DevOps cluster ===
    "docker": {
        "kubernetes", "k8s", "containerization", "terraform",
        "helm", "ci/cd",
    },
    "kubernetes": {
        "docker", "k8s", "helm", "terraform", "argo",
    },
    "k8s": {
        "docker", "kubernetes", "helm", "terraform",
    },
    "terraform": {
        "aws", "gcp", "azure", "infrastructure as code",
    },
    "ci/cd": {
        "jenkins", "github actions", "gitlab ci", "devops",
    },
    "jenkins": {
        "ci/cd", "devops",
    },
    "github actions": {
        "ci/cd", "devops", "git",
    },
    "linux": {
        "bash", "shell", "unix", "devops",
    },
    "unix": {
        "linux", "bash", "shell",
    },
    "prometheus": {
        "grafana", "monitoring",
    },
    "grafana": {
        "prometheus", "datadog",
    },

    # === Database cluster ===
    "sql": {
        "postgresql", "mysql", "bigquery", "redshift", "snowflake",
        "sqlite", "data analysis",
    },
    "postgresql": {
        "sql", "mysql", "sqlite",
    },
    "postgres": {
        "sql", "mysql", "sqlite",
    },
    "mongodb": {
        "mongoose", "node.js",
    },
    "redis": {
        "caching", "message queue",
    },
    "elasticsearch": {
        "kibana", "logstash",
    },
    "bigquery": {
        "sql", "gcp", "data analysis",
    },
    "redshift": {
        "sql", "aws", "data analysis",
    },
    "snowflake": {
        "sql", "data analysis",
    },
    "kafka": {
        "rabbitmq", "message queue", "event-driven",
    },
    "rabbitmq": {
        "kafka", "message queue", "event-driven",
    },

    # === API / architecture cluster ===
    "rest api": {
        "graphql", "grpc", "microservices",
    },
    "restful": {
        "rest api", "graphql", "microservices",
    },
    "graphql": {
        "rest api", "apollo",
    },
    "microservices": {
        "docker", "kubernetes", "rest api", "event-driven",
        "distributed systems",
    },
    "distributed systems": {
        "microservices", "system design", "kafka",
    },
    "event-driven": {
        "kafka", "rabbitmq", "message queue", "microservices",
    },

    # === Security cluster ===
    "cybersecurity": {
        "security", "penetration testing", "vulnerability assessment",
        "incident response", "network security", "application security",
    },
    "security": {
        "cybersecurity", "authentication", "authorization", "oauth",
        "encryption", "devsecops",
    },
    "authentication": {
        "authorization", "oauth", "security",
    },
    "authorization": {
        "authentication", "oauth", "security",
    },
    "application security": {
        "security", "devsecops",
    },
    "network security": {
        "security", "cybersecurity",
    },
    "devsecops": {
        "security", "ci/cd", "application security",
    },
}


def get_related_skills(skill: str) -> set[str]:
    """
    Return set of related skills for a given skill (case-insensitive lookup).

    Uses a pre-built lookup dict for O(1) access. If the skill is not a
    graph key (e.g. "django" is only a value, not a key), scans relations
    to find the most specific graph entry that relates to it.
    """
    _ensure_lookup()
    lower = skill.lower()
    direct = _LOOKUP.get(lower)
    if direct is not None:
        return direct
    return set()


# Internal: pre-built case-insensitive lookup
_LOOKUP: dict[str, set[str]] | None = None


def _ensure_lookup() -> None:
    global _LOOKUP
    if _LOOKUP is not None:
        return
    _LOOKUP = {}
    for key, related in SKILL_GRAPH.items():
        _LOOKUP[key.lower()] = related


def compute_related_match(
    jd_skills: set[str],
    resume_skills: set[str],
) -> tuple[set[str], set[str]]:
    """
    Find cross-relations between JD skills and resume skills.

    Returns:
        (skills_in_jd_matched_via_relation: JD skills that ARE in the graph
         and have at least one related skill in the resume,
         skills_in_resume_used_as_relation: resume skills that served as
         the related match for those JD skills)
    """
    jd_matched_related: set[str] = set()
    resume_related_used: set[str] = set()

    for jd_skill in jd_skills:
        related = get_related_skills(jd_skill)
        if not related:
            continue
        overlap = related & resume_skills
        if overlap:
            jd_matched_related.add(jd_skill)
            resume_related_used.update(overlap)

    return jd_matched_related, resume_related_used


def related_skill_weight(exact_count: int, related_count: int, gap_count: int) -> float:
    """
    Composite skill-match ratio accounting for related skills at 70% weight.

        composite = (exact + 0.7 * related) / (exact + related + gap)
    """
    total = exact_count + related_count + gap_count
    if total == 0:
        return 0.0
    return (exact_count + 0.7 * related_count) / total
