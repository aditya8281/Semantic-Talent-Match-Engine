"""
Meta Judge — intelligent score synthesis from the 5-judge panel.

Instead of a fixed weighted average, the meta judge:
  1. Classifies the score profile into an archetype
  2. Applies archetype-specific calibration (bias correction)
  3. Returns a calibrated meta-score with narrative explanation

This catches patterns a weighted average misses:
  - Semantic high + skills low → generalist who talks a good game
  - Projects high + experience low → rising talent, score up slightly
  - Experience high + education low → career-changer, trust experience more
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# ── Archetype definitions ──────────────────────────────────────────────
# Each archetype has: description, adjustment multipliers per judge,
# confidence penalty/bonus, and suggestion template.

ARCHETYPES: dict[str, dict[str, Any]] = {
    "strong_match": {
        "description": "Candidate aligns well across all dimensions",
        "multipliers": {"semantic": 1.0, "skills": 1.0, "experience": 1.0, "education": 1.0, "projects": 1.0},
        "confidence_bonus": 0.05,
        "suggestion": "Strong overall fit. Emphasize concrete metrics and outcomes in matched areas.",
    },
    "skills_first": {
        "description": "Hands-on practitioner — skills beat articulation",
        "multipliers": {"semantic": 0.85, "skills": 1.05, "experience": 1.0, "education": 1.0, "projects": 1.05},
        "confidence_bonus": 0.0,
        "suggestion": "Strong technical alignment. Help the candidate articulate their impact with structured examples.",
    },
    "conceptual_match": {
        "description": "Good communicator with domain awareness — verify depth",
        "multipliers": {"semantic": 0.95, "skills": 1.05, "experience": 1.0, "education": 1.0, "projects": 1.05},
        "confidence_bonus": -0.03,
        "suggestion": "Candidate understands the domain well. Probe for hands-on depth in key skill areas.",
    },
    "rising_talent": {
        "description": "Early-career candidate with strong project evidence",
        "multipliers": {"semantic": 0.95, "skills": 1.0, "experience": 0.90, "education": 1.0, "projects": 1.10},
        "confidence_bonus": -0.02,
        "suggestion": "Promising early-career profile. Projects demonstrate capability beyond experience years.",
    },
    "career_changer": {
        "description": "Experienced professional transitioning domains",
        "multipliers": {"semantic": 0.90, "skills": 1.05, "experience": 0.90, "education": 0.95, "projects": 1.10},
        "confidence_bonus": -0.05,
        "suggestion": "Valuable cross-domain experience. Emphasize transferable skills and relevant project work.",
    },
    "overqualified": {
        "description": "Credentials significantly exceed role requirements",
        "multipliers": {"semantic": 0.95, "skills": 0.95, "experience": 0.90, "education": 0.85, "projects": 0.95},
        "confidence_bonus": -0.08,
        "suggestion": "Strong credentials — consider retention risk for the role level. May be better suited for senior positions.",
    },
    "domain_expert": {
        "description": "Deep domain experience with moderate breadth",
        "multipliers": {"semantic": 0.90, "skills": 1.0, "experience": 1.10, "education": 0.95, "projects": 1.05},
        "confidence_bonus": 0.02,
        "suggestion": "Deep domain expertise. Verify breadth across adjacent skill areas needed for the role.",
    },
    "mismatch": {
        "description": "Limited alignment across all dimensions",
        "multipliers": {"semantic": 1.0, "skills": 1.0, "experience": 1.0, "education": 1.0, "projects": 1.0},
        "confidence_bonus": -0.10,
        "suggestion": "Limited alignment with this specific role. Consider targeting positions matching existing profile.",
    },
}

# ── Threshold profile → archetype mapping ─────────────────────────────

# Each rule: (archetype, {dim: (min, max)}, key_dim_dominance)
# Rules checked in order; first match wins.
ARCHETYPE_RULES = [
    # Strong match: all >= 0.7
    ("strong_match", {"semantic": (0.70, 1.0), "skills": (0.70, 1.0), "experience": (0.60, 1.0), "education": (0.50, 1.0), "projects": (0.60, 1.0)}),
    # Domain expert: experience high, semantic moderate+
    ("domain_expert", {"semantic": (0.50, 1.0), "experience": (0.80, 1.0), "skills": (0.40, 1.0), "education": (0.0, 1.0), "projects": (0.50, 1.0)}),
    # Rising talent: projects high, experience low, semantic moderate+
    ("rising_talent", {"projects": (0.70, 1.0), "experience": (0.0, 0.50), "semantic": (0.50, 1.0), "skills": (0.40, 1.0), "education": (0.0, 1.0)}),
    # Skills-first: skills high, semantic moderate or lower
    ("skills_first", {"skills": (0.70, 1.0), "semantic": (0.0, 0.80), "experience": (0.30, 1.0), "projects": (0.30, 1.0)}),
    # Conceptual match: semantic high, skills moderate or lower
    ("conceptual_match", {"semantic": (0.70, 1.0), "skills": (0.0, 0.65), "experience": (0.20, 1.0), "projects": (0.20, 1.0)}),
    # Overqualified: education + experience both high
    ("overqualified", {"education": (0.80, 1.0), "experience": (0.75, 1.0), "semantic": (0.40, 1.0), "skills": (0.40, 1.0)}),
    # Career changer: experience moderate, projects moderate+, but semantic/skills lower
    ("career_changer", {"experience": (0.50, 1.0), "projects": (0.50, 1.0), "semantic": (0.20, 0.70), "skills": (0.20, 0.70)}),
    # Mismatch: everything low
    ("mismatch", {"semantic": (0.0, 0.40), "skills": (0.0, 0.40), "experience": (0.0, 0.50)}),
]


def classify_archetype(judge_results: list[dict]) -> str:
    """Classify the candidate profile into an archetype based on judge score patterns.

    Args:
        judge_results: In order [semantic, skills, experience, education, projects]
                       Each has {"score": float}

    Returns: Archetype key string.
    """
    names = ["semantic", "skills", "experience", "education", "projects"]
    scores = {}
    for i, result in enumerate(judge_results):
        name = names[i] if i < len(names) else f"judge_{i}"
        scores[name] = result.get("score", 0.0)

    for archetype, rule in ARCHETYPE_RULES:
        match = True
        for dim, (lo, hi) in rule.items():
            val = scores.get(dim, 0.0)
            if val < lo or val > hi:
                match = False
                break
        if match:
            return archetype

    # Fallback: if all NaN/zero, call mismatch
    if all(s < 0.1 for s in scores.values()):
        return "mismatch"

    # Default: strong_match if all reasonable, else skills_first
    if scores.get("semantic", 0.0) >= 0.6 and scores.get("skills", 0.0) >= 0.5:
        return "strong_match"
    return "skills_first"


def compute_meta_score(
    judge_results: list[dict],
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Compute a meta-score from the 5-judge panel using archetype-aware calibration.

    Args:
        judge_results: In order [semantic, skills, experience, education, projects]
        weights: Optional override for base weights (default from JUDGE_WEIGHTS)

    Returns:
        {
            "score": float,         # Calibrated meta-score (0-1)
            "base_score": float,     # Uncalibrated weighted average
            "archetype": str,        # Classified archetype key
            "archetype_description": str,
            "confidence": float,     # 0-1 confidence in the score
            "suggestion": str,       # Archetype-specific suggestion
            "judge_pattern": {...},   # Per-judge scores with calibration applied
        }
    """
    if weights is None:
        from app.judges.judges import JUDGE_WEIGHTS
        weights = JUDGE_WEIGHTS

    names = ["semantic", "skills", "experience", "education", "projects"]
    scores = {}
    for i, result in enumerate(judge_results):
        name = names[i] if i < len(names) else f"judge_{i}"
        scores[name] = result.get("score", 0.0)

    # 1. Compute base weighted average
    total = sum(scores.get(n, 0.0) * weights.get(n, 0.1) for n in names)
    weight_sum = sum(weights.get(n, 0.1) for n in names)
    base_score = total / max(weight_sum, 0.01)

    # 2. Classify archetype
    archetype_key = classify_archetype(judge_results)
    archetype_info = ARCHETYPES.get(archetype_key, ARCHETYPES["mismatch"])

    # 3. Apply archetype calibration multipliers
    multipliers = archetype_info["multipliers"]
    calibrated_total = sum(
        scores.get(n, 0.0) * weights.get(n, 0.1) * multipliers.get(n, 1.0)
        for n in names
    )
    calibrated_weight_sum = sum(
        weights.get(n, 0.1) * multipliers.get(n, 1.0)
        for n in names
    )
    archetype_score = calibrated_total / max(calibrated_weight_sum, 0.01)

    # 4. Blend: 70% archetype-calibrated, 30% base (conservative blending)
    meta_score = 0.70 * archetype_score + 0.30 * base_score
    meta_score = max(0.0, min(1.0, meta_score))

    # 5. Confidence: variance-based + archetype bonus/penalty
    raw_scores = [scores.get(n, 0.0) for n in names]
    mean = sum(raw_scores) / len(raw_scores) if raw_scores else 0.0
    variance = sum((s - mean) ** 2 for s in raw_scores) / len(raw_scores) if raw_scores else 0.0
    base_confidence = max(0.0, min(1.0, 1.0 - variance * 3))
    confidence = max(0.0, min(1.0, base_confidence + archetype_info.get("confidence_bonus", 0.0)))

    # 6. Per-judge calibrated scores (for display)
    judge_pattern = {}
    for name in names:
        raw = scores.get(name, 0.0)
        mult = multipliers.get(name, 1.0)
        judge_pattern[name] = {
            "raw_score": round(raw, 4),
            "weight": weights.get(name, 0.1),
            "calibrated_score": round(raw * mult, 4),
            "multiplier": mult,
        }

    return {
        "score": round(meta_score, 4),
        "base_score": round(base_score, 4),
        "archetype": archetype_key,
        "archetype_description": archetype_info["description"],
        "confidence": round(confidence, 4),
        "suggestion": archetype_info["suggestion"],
        "judge_pattern": judge_pattern,
    }
