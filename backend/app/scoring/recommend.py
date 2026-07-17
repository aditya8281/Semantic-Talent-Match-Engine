"""
Recommendation Engine — generates actionable recommendations based on
the candidate's profile, skill gaps, and the current analysis.

Instead of only scoring match, recommends:
  - Missing skills to acquire (with learning resources)
  - Alternative roles that fit the candidate's profile
  - Research areas aligned with demonstrated interests
  - Courses / certifications to close gaps
  - Career directions based on persona + maturity

Output: typed recommendation objects with relevance scores.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

# ── Skill-to-course mapping (curated) ──────────────────────────────────
SKILL_COURSES: dict[str, list[dict[str, str]]] = {
    "python": [
        {"name": "Python for Everybody", "platform": "Coursera", "url": "https://www.coursera.org/specializations/python"},
        {"name": "Comprehensive Python", "platform": "Boot.dev", "url": "https://boot.dev/"},
    ],
    "machine learning": [
        {"name": "Machine Learning Specialization", "platform": "Coursera (Stanford)", "url": "https://www.coursera.org/specializations/machine-learning-introduction"},
        {"name": "Hands-On ML", "platform": "O'Reilly", "url": "https://www.oreilly.com/library/view/hands-on-machine-learning/"},
    ],
    "deep learning": [
        {"name": "Deep Learning Specialization", "platform": "Coursera (deeplearning.ai)", "url": "https://www.coursera.org/specializations/deep-learning"},
    ],
    "pytorch": [
        {"name": "PyTorch for Deep Learning", "platform": "freeCodeCamp", "url": "https://www.freecodecamp.org/"},
    ],
    "kubernetes": [
        {"name": "CKAD Certification", "platform": "CNCF", "url": "https://www.cncf.io/certification/ckad/"},
    ],
    "aws": [
        {"name": "AWS Solutions Architect", "platform": "AWS Training", "url": "https://aws.amazon.com/training/"},
    ],
    "docker": [
        {"name": "Docker Mastery", "platform": "Udemy", "url": "https://www.udemy.com/"},
    ],
    "sql": [
        {"name": "SQL for Data Analysis", "platform": "Mode Analytics", "url": "https://mode.com/sql-tutorial/"},
    ],
    "react": [
        {"name": "React Documentation (Beta)", "platform": "react.dev", "url": "https://react.dev/learn"},
    ],
    "system design": [
        {"name": "System Design Interview", "platform": "Alex Xu", "url": "https://www.amazon.com/System-Design-Interview-Insiders-Guide/"},
    ],
}


def recommend_skill_gaps(
    missing_skills: list[str],
    existing_skills: list[str],
    max_recommendations: int = 5,
) -> list[dict[str, Any]]:
    """Recommend skills to learn + linked courses."""
    recs: list[dict[str, Any]] = []
    seen = set(existing_skills)

    for skill in missing_skills:
        if skill.lower() in seen:
            continue
        courses = SKILL_COURSES.get(skill.lower(), [])
        recs.append({
            "type": "skill",
            "recommendation": f"Learn {skill}",
            "skill": skill,
            "relevance": 0.8,
            "courses": courses[:3],
            "reason": f"Required or preferred in the job description",
        })
        seen.add(skill.lower())

    recs.sort(key=lambda r: -r["relevance"])
    return recs[:max_recommendations]


def recommend_alternative_roles(
    candidate_persona: dict[str, Any] | None,
    skill_maturity: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """Recommend alternative roles based on skill profile."""
    recs: list[dict[str, Any]] = []

    if not skill_maturity:
        return recs

    # Detect strong skills
    strong_skills = [
        name for name, info in (skill_maturity or {}).items()
        if info.get("level") in ("expert", "advanced") and info.get("confidence", 0) > 0.6
    ]
    strong_set = set(s.lower() for s in strong_skills)

    # Role mapping based on skill fingerprints
    role_fingerprints: list[tuple[str, set[str], str]] = [
        ("Data Engineer", {"python", "sql", "airflow", "spark", "kafka", "etl"},
         "Your data skills translate well to data engineering roles"),
        ("ML Engineer", {"python", "pytorch", "tensorflow", "mlops", "docker", "kubernetes"},
         "Your ML and infrastructure skills fit MLOps/ML engineering roles"),
        ("DevOps Engineer", {"docker", "kubernetes", "terraform", "ci/cd", "aws", "linux"},
         "Your infrastructure skills align with DevOps/SRE roles"),
        ("Backend Engineer", {"python", "java", "go", "node.js", "postgresql", "api"},
         "Your backend skills are a strong fit for server-side roles"),
        ("Full Stack Engineer", {"react", "node.js", "python", "javascript", "typescript"},
         "Your breadth across frontend and backend suits full-stack roles"),
        ("Data Scientist", {"python", "statistics", "machine learning", "sql", "nlp"},
         "Your analytical skills profile fits data science roles"),
    ]

    for role, fingerprint, reason in role_fingerprints:
        overlap = len(strong_set & fingerprint)
        if overlap >= 2:
            confidence = min(overlap / len(fingerprint) * 1.5, 0.95)
            recs.append({
                "type": "role",
                "recommendation": f"Consider {role} roles",
                "skill": "",
                "relevance": round(confidence, 2),
                "courses": [],
                "reason": reason,
            })

    recs.sort(key=lambda r: -r["relevance"])
    return recs[:3]


def recommend_research_areas(
    skill_maturity: dict[str, Any] | None,
    project_importance: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """Recommend research areas based on project experience."""
    recs: list[dict[str, Any]] = []

    if not project_importance or not project_importance.get("projects"):
        return recs

    # Detect themes from project tech stacks
    all_techs: list[str] = []
    for p in project_importance.get("projects", []):
        all_techs.extend(p.get("detected_tech", []))

    tech_set = set(t.lower() for t in all_techs)
    area_map: list[tuple[str, set[str], str]] = [
        ("NLP / LLMs", {"nlp", "pytorch", "transformer", "attention", "text", "language"},
         "Your projects involve language processing — consider diving deeper into LLM research"),
        ("Computer Vision", {"computer vision", "opencv", "image", "detection", "segmentation", "cnn"},
         "Your image-related project work aligns with the CV research track"),
        ("MLOps / Infrastructure", {"docker", "kubernetes", "mlops", "ci/cd", "terraform"},
         "Your infrastructure skills point toward production ML systems research"),
        ("Distributed Systems", {"kafka", "spark", "distributed", "consensus", "raft"},
         "Your systems experience fits distributed computing research"),
        ("Human-Computer Interaction", {"react", "typescript", "frontend", "user", "ux"},
         "Your frontend work + ML background is ideal for HCI + AI research"),
    ]

    for area, keywords, reason in area_map:
        overlap = len(tech_set & keywords)
        if overlap >= 1:
            confidence = min(overlap / 3.0, 0.9)
            recs.append({
                "type": "research",
                "recommendation": f"Explore {area}",
                "skill": area,
                "relevance": round(confidence, 2),
                "courses": [],
                "reason": reason,
            })

    recs.sort(key=lambda r: -r["relevance"])
    return recs[:3]


def generate_recommendations(
    missing_skills: list[str],
    existing_skills: list[str],
    candidate_persona: dict[str, Any] | None = None,
    skill_maturity: dict[str, Any] | None = None,
    project_importance: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate all recommendation types."""
    recs: list[dict[str, Any]] = []

    recs.extend(recommend_skill_gaps(missing_skills, existing_skills))
    recs.extend(recommend_alternative_roles(candidate_persona, skill_maturity))
    recs.extend(recommend_research_areas(skill_maturity, project_importance))

    return recs
