"""
Adaptive Scoring — dynamically adjusts judge weights based on JD intent/role.

Instead of fixed weights for every job, adapts them:
  - Research/AI roles → weight research, projects, education higher
  - Backend/Infra roles → weight experience, projects, semantic higher
  - Frontend roles → weight skill match, projects higher
  - General → default balanced weights

Output: per-role weight profiles + adjusted composite score.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

# ── Weight profiles per role type ───────────────────────────────────────
# Each profile specifies weight multipliers or overrides per judge key.

WEIGHT_PROFILES: dict[str | None, dict[str, float]] = {
    # Default balanced profile
    None: {
        "semantic": 0.25,
        "skills": 0.25,
        "experience": 0.20,
        "education": 0.10,
        "projects": 0.20,
    },
    "ai_engineer": {
        "semantic": 0.20,
        "skills": 0.25,
        "experience": 0.15,
        "education": 0.15,
        "projects": 0.25,
    },
    "ml_engineer": {
        "semantic": 0.20,
        "skills": 0.25,
        "experience": 0.15,
        "education": 0.15,
        "projects": 0.25,
    },
    "nlp_engineer": {
        "semantic": 0.20,
        "skills": 0.20,
        "experience": 0.15,
        "education": 0.15,
        "projects": 0.30,
    },
    "backend_engineer": {
        "semantic": 0.20,
        "skills": 0.20,
        "experience": 0.25,
        "education": 0.10,
        "projects": 0.25,
    },
    "frontend_engineer": {
        "semantic": 0.15,
        "skills": 0.30,
        "experience": 0.20,
        "education": 0.10,
        "projects": 0.25,
    },
    "full_stack": {
        "semantic": 0.20,
        "skills": 0.25,
        "experience": 0.20,
        "education": 0.10,
        "projects": 0.25,
    },
    "data_engineer": {
        "semantic": 0.20,
        "skills": 0.25,
        "experience": 0.20,
        "education": 0.10,
        "projects": 0.25,
    },
    "data_scientist": {
        "semantic": 0.25,
        "skills": 0.20,
        "experience": 0.15,
        "education": 0.15,
        "projects": 0.25,
    },
    "devops_engineer": {
        "semantic": 0.20,
        "skills": 0.25,
        "experience": 0.25,
        "education": 0.05,
        "projects": 0.25,
    },
    "security_engineer": {
        "semantic": 0.20,
        "skills": 0.30,
        "experience": 0.20,
        "education": 0.10,
        "projects": 0.20,
    },
    "research_scientist": {
        "semantic": 0.20,
        "skills": 0.15,
        "experience": 0.10,
        "education": 0.25,
        "projects": 0.30,
    },
}

# ── Intent-based adjustments ────────────────────────────────────────────
# Applied as multipliers on top of role-based weights

INTENT_MODIFIERS: dict[str, dict[str, float]] = {
    "research": {"education": 1.3, "projects": 1.2, "skills": 0.9},
    "build": {"projects": 1.2, "skills": 1.1},
    "deploy": {"experience": 1.2, "skills": 1.1, "projects": 1.1},
    "improve": {"experience": 1.2, "projects": 1.1},
    "maintain": {"experience": 1.3, "education": 0.8},
    "evaluate": {"skills": 1.2, "education": 1.1},
}


def get_adaptive_weights(
    role_type: str | None = None,
    primary_intent: str | None = None,
) -> dict[str, float]:
    """Get adaptive weights based on role type and intent.

    Args:
        role_type: Detected role from JD intent classifier.
        primary_intent: Primary intent from JD intent classifier.

    Returns:
        Dict of {judge_key: weight} summing to 1.0
    """
    # Start with role-based profile or default
    weights = dict(WEIGHT_PROFILES.get(role_type, WEIGHT_PROFILES[None]))

    # Apply intent modifiers on top
    if primary_intent and primary_intent in INTENT_MODIFIERS:
        for key, mult in INTENT_MODIFIERS[primary_intent].items():
            if key in weights:
                weights[key] *= mult

    # Normalize to sum to 1.0
    total = sum(weights.values())
    if total > 0:
        weights = {k: v / total for k, v in weights.items()}

    # Clamp tiny values
    weights = {k: max(v, 0.01) for k, v in weights.items()}
    total = sum(weights.values())
    weights = {k: v / total for k, v in weights.items()}

    return weights


def compute_adaptive_score(
    judge_scores: dict[str, float],
    role_type: str | None = None,
    primary_intent: str | None = None,
) -> dict[str, Any]:
    """Compute composite score with adaptive weights.

    Returns:
        {
            "composite": float,
            "weights": {judge: weight},
            "role_type": str | None,
            "intent": str | None,
            "contributions": {judge: contribution_value},
        }
    """
    weights = get_adaptive_weights(role_type, primary_intent)

    contributions = {}
    weighted_sum = 0.0
    for key, weight in weights.items():
        score = judge_scores.get(key, 0.0)
        contributions[key] = round(score * weight, 4)
        weighted_sum += score * weight

    composite = max(0.0, min(1.0, weighted_sum))

    return {
        "composite": round(composite, 3),
        "weights": {k: round(v, 4) for k, v in weights.items()},
        "role_type": role_type,
        "intent": primary_intent,
        "contributions": contributions,
    }
