"""
Technology Evolution — semantic normalization of technology names.

Maps specific technologies to their concept families so matching
understands that TensorFlow and PyTorch are both "Deep Learning Frameworks"
and MongoDB and DynamoDB are both "NoSQL Databases".

Core functions:
  - normalize(tech_name) → (canonical_form, parent_concept, confidence)
  - get_tech_family(tech_name) → family_name (e.g. "deep_learning_framework")
  - normalize_skill_set(skills) → list of de-duplicated canonicals + families

Uses ontology.py's tree to perform the normalization.
"""

import logging

from app.analysis.ontology import (
    get_parent_concepts,
    get_child_skills,
    normalize_skill_name,
)

logger = logging.getLogger(__name__)

# ── Technology family labels ───────────────────────────────────────────
# Maps ontology parent concepts to display-friendly family names.
# A technology that's a child of one of these gets mapped to its family.

FAMILY_LABELS: dict[str, str] = {
    "machine_learning": "Machine Learning",
    "deep_learning": "Deep Learning",
    "supervised_learning": "Machine Learning",
    "unsupervised_learning": "Machine Learning",
    "reinforcement_learning": "Machine Learning",
    "nlp": "NLP",
    "computer_vision": "Computer Vision",
    "llm": "Large Language Models",
    "generative_ai": "Generative AI",
    "mlops": "MLOps",
    "programming_languages": "Programming Language",
    "python": "Python Ecosystem",
    "javascript": "JavaScript Ecosystem",
    "frontend": "Frontend Framework",
    "backend": "Backend Framework",
    "web_development": "Web Development",
    "relational": "Relational Database",
    "nosql": "NoSQL Database",
    "cache_and_queue": "Caching / Message Queue",
    "search": "Search Technology",
    "warehouse": "Data Warehouse",
    "cloud_platforms": "Cloud Platform",
    "aws": "AWS",
    "gcp": "GCP",
    "azure": "Azure",
    "containerization": "Containerization",
    "orchestration": "Orchestration",
    "iac": "Infrastructure as Code",
    "cicd": "CI/CD",
    "monitoring": "Monitoring",
    "etl": "ETL / Data Pipeline",
    "streaming": "Stream Processing",
    "big_data": "Big Data",
    "application_security": "Application Security",
    "identity": "Identity & Access Management",
    "architecture": "System Architecture",
    "testing": "Testing",
    "version_control": "Version Control",
    "databases": "Database",
    "devops": "DevOps",
    "data_engineering": "Data Engineering",
    "security": "Security",
    "software_engineering": "Software Engineering",
    "artificial_intelligence": "Artificial Intelligence",
    "data_science": "Data Science",
}

# Fallback families for common unclassified techs
DIRECT_FAMILIES: dict[str, str] = {
    "fastapi": "Backend Framework",
    "django": "Backend Framework",
    "flask": "Backend Framework",
    "spring": "Backend Framework",
    "react": "Frontend Framework",
    "vue": "Frontend Framework",
    "angular": "Frontend Framework",
    "pytorch": "Deep Learning Framework",
    "tensorflow": "Deep Learning Framework",
    "keras": "Deep Learning Framework",
    "docker": "Containerization",
    "kubernetes": "Container Orchestration",
    "postgresql": "Relational Database",
    "mongodb": "NoSQL Database",
    "redis": "Caching",
    "kafka": "Event Streaming",
    "pandas": "Data Manipulation",
    "numpy": "Scientific Computing",
    "scikit-learn": "Machine Learning Toolkit",
}


def get_tech_family(tech_name: str) -> str | None:
    """Get the technology family name for a given technology.

    "pytorch" → "Deep Learning Framework"
    "mongodb" → "NoSQL Database"
    "docker" → "Containerization"
    Returns None if no family can be determined.
    """
    lower = tech_name.lower().strip()

    # Fast path: direct family mapping
    if lower in DIRECT_FAMILIES:
        return DIRECT_FAMILIES[lower]

    # Try ontology parents
    parents = get_parent_concepts(lower)
    for parent in parents:
        if parent in FAMILY_LABELS:
            return FAMILY_LABELS[parent]

    # Try canonical normalized name
    canonical = normalize_skill_name(lower)
    if canonical != lower:
        parents = get_parent_concepts(canonical)
        for parent in parents:
            if parent in FAMILY_LABELS:
                return FAMILY_LABELS[parent]

    return None


def normalize(tech_name: str) -> tuple[str, str | None, float]:
    """Normalize a technology name to its canonical form and family.

    Returns:
        (canonical_name, family_name_or_None, confidence)
    """
    lower = tech_name.lower().strip()
    canonical = normalize_skill_name(lower)
    family = get_tech_family(lower)

    confidence = 1.0
    if family:
        confidence = 0.9
    elif canonical != lower:
        confidence = 0.7
    else:
        confidence = 0.5

    return canonical, family, confidence


def normalize_skill_set(skills: list[str]) -> list[dict]:
    """Normalize a list of skills to their canonical forms + families.

    Returns list of dicts:
        {"original": "...", "canonical": "...", "family": "...", "confidence": 0.9}
    """
    results: list[dict] = []
    seen: set[str] = set()

    for skill in skills:
        canonical, family, confidence = normalize(skill)
        dedup_key = family or canonical
        if dedup_key in seen:
            continue
        seen.add(dedup_key)
        results.append({
            "original": skill.lower(),
            "canonical": canonical,
            "family": family,
            "confidence": confidence,
        })

    return results


def get_equivalent_techs(tech_name: str) -> list[str]:
    """Find equivalent technologies in the same family.

    "pytorch" → ["tensorflow", "keras", ...] (all deep learning frameworks)
    Returns empty list if no family or no equivalents.
    """
    family = get_tech_family(tech_name)
    if not family:
        return []

    # Find which ontology node maps to this family
    parent_key = None
    for key, label in FAMILY_LABELS.items():
        if label == family:
            parent_key = key
            break

    if not parent_key:
        return []

    children = get_child_skills(parent_key)
    return [c for c in children if c != tech_name.lower()][:10]


def get_concept_similarity(tech_a: str, tech_b: str) -> float:
    """Score how conceptually similar two technologies are (0-1).

    Same family = 0.7
    Related families (e.g. Relational Database + NoSQL Database) = 0.3
    Unrelated = 0.0
    Same tech = 1.0
    """
    if tech_a.lower() == tech_b.lower():
        return 1.0

    family_a = get_tech_family(tech_a)
    family_b = get_tech_family(tech_b)

    if not family_a or not family_b:
        return 0.0
    if family_a == family_b:
        return 0.7

    # Related family pairs
    RELATED_FAMILIES: set[tuple[str, str]] = {
        ("Relational Database", "NoSQL Database"),
        ("NoSQL Database", "Relational Database"),
        ("Frontend Framework", "Backend Framework"),
        ("Backend Framework", "Frontend Framework"),
        ("Containerization", "Container Orchestration"),
        ("Container Orchestration", "Containerization"),
        ("Cloud Platform", "Cloud Platform"),
        ("AWS", "GCP"), ("GCP", "AWS"), ("Azure", "GCP"), ("GCP", "Azure"),
        ("AWS", "Azure"), ("Azure", "AWS"),
        ("Caching", "Caching / Message Queue"),
        ("Caching / Message Queue", "Caching"),
    }
    if (family_a, family_b) in RELATED_FAMILIES:
        return 0.3

    return 0.0
