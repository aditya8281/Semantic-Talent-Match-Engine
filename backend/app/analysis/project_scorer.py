"""
Project Importance Scorer — evaluates each project on multiple quality dimensions.

Dimensions:
  - Difficulty: technical complexity (infra, distributed systems, low-level, ...)
  - Scale: user/data/team size indicators
  - Originality: novel, custom, first-of-its-kind
  - Business Value: revenue, cost savings, user growth
  - AI Usage: ML models, AI features
  - Impact: measurable outcomes (%, users, latency reduction)
  - Production Quality: deployed, live, production-tested

Output: per-project scores + composite, tech stack detected, key metrics.
"""

import logging
import re

from app.understanding.schemas import StructuredProfile, SectionInfo

logger = logging.getLogger(__name__)

# ── Scale indicator keywords ──────────────────────────────────────────
SCALE_SIGNALS: dict[str, float] = {
    "million": 0.9, "billion": 1.0, "thousand": 0.6,
    "100k": 0.7, "10k": 0.6, "1k": 0.5,
    "scal": 0.6, "high-throughput": 0.8, "high traffic": 0.7,
    "distributed": 0.7, "large-scale": 0.8,
    "concurrent": 0.6, "millions of": 0.9,
}

# ── Difficulty signals ────────────────────────────────────────────────
DIFFICULTY_SIGNALS: dict[str, float] = {
    "distributed system": 0.9, "distributed": 0.7,
    "real-time": 0.7, "real time": 0.7,
    "low-latency": 0.8, "low latency": 0.8,
    "kubernetes": 0.5, "k8s": 0.5, "microservices": 0.6,
    "custom": 0.5, "from scratch": 0.6,
    "optimization": 0.6, "compiler": 0.8,
    "protocol": 0.6, "embedded": 0.7,
}

# ── Business value signals ────────────────────────────────────────────
BIZ_SIGNALS: dict[str, float] = {
    "revenue": 0.8, "cost reduction": 0.8, "cost saving": 0.8,
    "growth": 0.6, "conversion": 0.7, "retention": 0.7,
    "customer": 0.5, "client": 0.5, "stakeholder": 0.4,
    "roi": 0.9, "profit": 0.8, "monetiz": 0.7,
}

# ── AI usage signals ─────────────────────────────────────────────────
AI_SIGNALS: dict[str, float] = {
    "machine learning": 0.8, "deep learning": 0.8,
    "neural network": 0.8, "nlp": 0.7, "computer vision": 0.7,
    "llm": 0.8, "gpt": 0.7, "rag": 0.7, "embedding": 0.6,
    "recommendation": 0.7, "predict": 0.6, "classif": 0.6,
    "model": 0.5, "training": 0.6, "inference": 0.7,
    "transformer": 0.7, "pytorch": 0.6, "tensorflow": 0.6,
}

# ── Production signals ───────────────────────────────────────────────
PROD_SIGNALS: dict[str, float] = {
    "deployed": 0.8, "production": 0.9, "live": 0.7,
    "ci/cd": 0.7, "monitoring": 0.7, "a/b test": 0.7,
    "shipped": 0.7, "launched": 0.7, "released": 0.7,
    "docker": 0.5, "kubernetes": 0.6, "aws": 0.5,
    "api gateway": 0.5, "load balancing": 0.6,
}

# ── Impact signals (metrics) ──────────────────────────────────────────
IMPACT_PATTERN = re.compile(
    r"(\d+[%x]|improved|reduced|increased|accelerated|"
    r"\d+x speedup|\d+ms latency|\d+% [a-z]+)"
)


def score_project(project: SectionInfo) -> dict:
    """Score a single project across all dimensions.

    Returns dict with dimension scores, detected tech, and composite.
    """
    text = project.content.lower()
    heading = project.heading.lower()

    # Detect tech stack (entities from the project text)
    tech_keywords = [
        "python", "pytorch", "tensorflow", "react", "node.js", "fastapi",
        "docker", "kubernetes", "aws", "gcp", "postgresql", "redis",
        "kafka", "spark", "flink", "elasticsearch", "graphql",
        "typescript", "go", "rust", "java", "scala",
    ]
    detected_tech = [t for t in tech_keywords if t in text]

    # Dimension 1: Difficulty
    difficulty = 0.0
    for signal, weight in DIFFICULTY_SIGNALS.items():
        if signal in text:
            difficulty = max(difficulty, weight)
    if not difficulty:
        difficulty = 0.3  # baseline

    # Dimension 2: Scale
    scale = 0.1
    for signal, weight in SCALE_SIGNALS.items():
        if signal in text:
            scale = max(scale, weight)

    # Dimension 3: Originality
    originality = 0.3
    if any(w in text for w in ["novel", "custom-built", "from scratch", "first", "unique"]):
        originality = 0.7
    if any(w in text for w in ["patent", "state-of-the-art", "sota", "breakthrough"]):
        originality = 0.9

    # Dimension 4: Business Value
    biz_value = 0.0
    for signal, weight in BIZ_SIGNALS.items():
        if signal in text:
            biz_value = max(biz_value, weight)
    if not biz_value:
        biz_value = 0.2

    # Dimension 5: AI Usage
    ai_usage = 0.0
    for signal, weight in AI_SIGNALS.items():
        if signal in text:
            ai_usage = max(ai_usage, weight)

    # Dimension 6: Production Quality
    prod_quality = 0.0
    for signal, weight in PROD_SIGNALS.items():
        if signal in text:
            prod_quality = max(prod_quality, weight)
    if not prod_quality:
        prod_quality = 0.2

    # Dimension 7: Impact (measurable outcomes)
    impact_matches = IMPACT_PATTERN.findall(text)
    impact = min(len(impact_matches) * 0.25, 1.0)

    # Composite: weighted average
    WEIGHTS = {
        "difficulty": 0.20,
        "scale": 0.15,
        "originality": 0.15,
        "biz_value": 0.15,
        "ai_usage": 0.15,
        "prod_quality": 0.10,
        "impact": 0.10,
    }
    composite = (
        difficulty * WEIGHTS["difficulty"]
        + scale * WEIGHTS["scale"]
        + originality * WEIGHTS["originality"]
        + biz_value * WEIGHTS["biz_value"]
        + ai_usage * WEIGHTS["ai_usage"]
        + prod_quality * WEIGHTS["prod_quality"]
        + impact * WEIGHTS["impact"]
    )

    return {
        "heading": project.heading or "Untitled Project",
        "composite_score": round(composite, 3),
        "dimensions": {
            "difficulty": round(difficulty, 2),
            "scale": round(scale, 2),
            "originality": round(originality, 2),
            "business_value": round(biz_value, 2),
            "ai_usage": round(ai_usage, 2),
            "production_quality": round(prod_quality, 2),
            "impact": round(impact, 2),
        },
        "detected_tech": detected_tech,
        "impact_evidence": list(set(impact_matches)),
    }


def score_all_projects(profile: StructuredProfile) -> list[dict]:
    """Score all projects/research sections in the profile.

    Returns sorted list of project scores (highest composite first).
    """
    project_sections = profile.get_sections_by_type("project", "research")
    results = [score_project(s) for s in project_sections if len(s.content) > 20]
    results.sort(key=lambda r: -r["composite_score"])
    return results


def score_full(profile: StructuredProfile) -> dict:
    """Get overall project landscape from the profile.

    Returns summary stats + individual project scores.
    """
    scored = score_all_projects(profile)
    if not scored:
        return {
            "project_count": 0,
            "top_project": None,
            "average_score": 0.0,
            "max_score": 0.0,
            "projects": [],
            "top_techs": [],
        }

    # Aggregate tech usage across projects
    tech_counter: dict[str, int] = {}
    for p in scored:
        for tech in p.get("detected_tech", []):
            tech_counter[tech] = tech_counter.get(tech, 0) + 1
    top_techs = sorted(tech_counter, key=tech_counter.get, reverse=True)[:8]

    return {
        "project_count": len(scored),
        "top_project": scored[0]["heading"] if scored else None,
        "average_score": round(sum(p["composite_score"] for p in scored) / len(scored), 3),
        "max_score": scored[0]["composite_score"] if scored else 0.0,
        "projects": scored,
        "top_techs": top_techs,
    }
