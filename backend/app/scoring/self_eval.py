"""
Self-Evaluation — validates analysis quality before returning results.

Checks:
  - Are there contradictions between judges? (e.g. high semantic but low skill)
  - Are scores consistent with detected persona/intent?
  - Are any conclusions unsupported?
  - Are there reasonable alternative interpretations?

Output: quality flags, warnings, and confidence adjustments.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def self_evaluate(
    judge_scores: dict[str, float] | None = None,
    candidate_persona: dict[str, Any] | None = None,
    jd_intent: dict[str, Any] | None = None,
    contradictions: dict[str, Any] | None = None,
    skill_maturity: dict[str, Any] | None = None,
    project_importance: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run self-evaluation checks on the analysis.

    Returns:
        {
            "quality_score": float (0-1),
            "warnings": [str],
            "inconsistencies": [str],
            "corrections": [str],
            "confidence_adjustment": float,  # -1 to 1
        }
    """
    warnings: list[str] = []
    inconsistencies: list[str] = []
    corrections: list[str] = []

    # ── 1. Judge consistency checks ────────────────────────────────
    if judge_scores:
        scores = list(judge_scores.values())
        avg = sum(scores) / len(scores)
        for key, score in judge_scores.items():
            deviation = abs(score - avg)
            if deviation > 0.35:
                inconsistencies.append(
                    f"{key} score ({score:.0%}) deviates significantly "
                    f"from average ({avg:.0%})"
                )

        # Check for semantic/skill gap (common inconsistency)
        sem = judge_scores.get("semantic", 0)
        skl = judge_scores.get("skills", 0)
        if sem > 0.7 and skl < 0.3:
            warnings.append(
                "Semantic score is high but skill match is low. "
                "The resume may use JD-like language without the actual skills."
            )

        # Check for high contradiction
        if contradictions and contradictions.get("high_confidence", 0) > 2:
            warnings.append(
                f"{contradictions['high_confidence']} high-confidence contradictions "
                f"detected — some resume claims may be inaccurate."
            )

    # ── 2. Persona/intent consistency ──────────────────────────────
    if candidate_persona and jd_intent:
        persona_role = (candidate_persona.get("primary_role") or "").lower()
        jd_role = (jd_intent.get("role_type") or "").lower()

        if persona_role and jd_role and persona_role != jd_role:
            # Check if there's any overlap
            role_mapping = {
                "ai_engineer": ["ai engineer", "ml engineer", "nlp", "ai"],
                "ml_engineer": ["machine learning engineer", "ml", "ai"],
                "backend_engineer": ["backend", "back-end", "software engineer", "api"],
                "frontend_engineer": ["frontend", "front-end", "ui"],
                "data_engineer": ["data engineer", "data pipeline"],
                "data_scientist": ["data scientist", "analytics"],
                "devops_engineer": ["devops", "sre", "platform"],
                "research_scientist": ["research", "scientist", "applied"],
            }

            persona_categories = role_mapping.get(persona_role, [])
            jd_categories = role_mapping.get(jd_role, [])

            overlap = any(p in jc or jc in p for p in persona_categories for jc in jd_categories)
            if not overlap:
                warnings.append(
                    f"Role mismatch: candidate persona ({persona_role}) "
                    f"vs JD role ({jd_role}) — may affect scoring."
                )

    # ── 3. Skill maturity vs project evidence consistency ──────────
    if skill_maturity and project_importance:
        # Check if expert skills have project backing
        expert_skills = [
            name for name, info in skill_maturity.items()
            if info.get("level") == "expert"
        ]
        if expert_skills and not project_importance.get("projects"):
            warnings.append(
                f"{len(expert_skills)} expert-level skills detected "
                f"but no project evidence found to support them."
            )

    # ── 4. Overall corrections ────────────────────────────────────
    if len(warnings) == 0 and len(inconsistencies) == 0:
        corrections.append("Analysis is internally consistent — no corrections needed.")
        quality_score = 0.95
    elif len(warnings) <= 2 and len(inconsistencies) <= 1:
        corrections.append("Minor inconsistencies noted — scores are broadly reliable.")
        quality_score = 0.80
    else:
        corrections.append(
            f"Multiple inconsistencies ({len(warnings)} warnings, "
            f"{len(inconsistencies)} inconsistencies) — scores may be less reliable."
        )
        quality_score = 0.60

    # Confidence adjustment
    adj = 0.0
    adj -= len(warnings) * 0.05
    adj -= len(inconsistencies) * 0.08
    confidence_adjustment = max(-0.3, min(0.0, adj))

    return {
        "quality_score": round(quality_score, 3),
        "warnings": warnings[:5],
        "inconsistencies": inconsistencies[:5],
        "corrections": corrections[:3],
        "confidence_adjustment": round(confidence_adjustment, 3),
    }
