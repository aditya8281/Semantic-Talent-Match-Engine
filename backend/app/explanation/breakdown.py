"""
Score Breakdown Explainer — shows WHY a score landed where it did.

Takes judge scores + profile analysis and produces human-readable
per-dimension breakdowns explaining what helped, what hurt, and
how the composite score was computed.

Output: structured dict with per-judge reasoning, contribution weights,
actionable takeaways.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

# ── Judge display names and icon labels ─────────────────────────────────
JUDGE_META: dict[str, dict[str, str]] = {
    "semantic": {"label": "Semantic Match", "icon": "🔍", "verb": "understands"},
    "skills": {"label": "Skill Match", "icon": "⚡", "verb": "covers"},
    "experience": {"label": "Experience", "icon": "💼", "verb": "shows"},
    "education": {"label": "Education", "icon": "🎓", "verb": "meets"},
    "projects": {"label": "Projects", "icon": "📦", "verb": "demonstrates"},
}


def breakdown_judge_scores(
    judge_scores: dict[str, float],
    meta_judge: dict[str, Any] | None = None,
    candidate_persona: dict[str, Any] | None = None,
    jd_intent: dict[str, Any] | None = None,
    skill_maturity: dict[str, Any] | None = None,
    project_importance: dict[str, Any] | None = None,
    contradictions: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate structured score breakdown with per-judge reasoning.

    Returns:
        {
            "composite": float,
            "judge_breakdowns": [{key, label, score, weight, assessment, reason}],
            "overall_assessment": str,
            "key_drivers": [str],
            "concerns": [str],
            "explanation_parts": [str],
        }
    """
    weight_map = {
        "semantic": 0.25,
        "skills": 0.25,
        "experience": 0.20,
        "education": 0.10,
        "projects": 0.20,
    }

    breakdowns = []
    for key in ("semantic", "skills", "experience", "education", "projects"):
        score = judge_scores.get(key, 0.0)
        weight = weight_map.get(key, 0.15)
        meta = JUDGE_META.get(key, {"label": key, "icon": "", "verb": "scores"})

        if score >= 0.7:
            level = "strong"
        elif score >= 0.4:
            level = "moderate"
        else:
            level = "weak"

        reason = _judge_reason(key, score, level, judge_scores, meta_judge)

        breakdowns.append({
            "key": key,
            "label": meta["label"],
            "score": round(score, 3),
            "weight": weight,
            "level": level,
            "contribution": round(score * weight * 100),  # weighted contribution pct
            "reason": reason,
        })

    # Composite is the weighted average
    composite = sum(
        judge_scores.get(k, 0.0) * w for k, w in weight_map.items()
    )
    composite = max(0.0, min(1.0, composite))

    # Overall assessment
    if composite >= 0.7:
        overall = "Strong overall match across multiple dimensions."
    elif composite >= 0.4:
        overall = "Moderate match with notable gaps in key areas."
    else:
        overall = "Limited match — significant gaps across most dimensions."

    # Key drivers (top contributing factors)
    sorted_b = sorted(breakdowns, key=lambda b: -b["score"])
    drivers = []
    for b in sorted_b[:3]:
        if b["score"] >= 0.5:
            drivers.append(f"{b['label']} ({b['score']:.0%}) — {b['reason']}")

    # Concerns (lowest scoring, highest weight areas)
    concerns = []
    for b in sorted(breakdowns, key=lambda b: b["score"])[:2]:
        if b["score"] < 0.5:
            concerns.append(f"{b['label']} at {b['score']:.0%} — {b['reason']}")

    # Pull in contradiction concerns
    if contradictions and contradictions.get("high_confidence", 0) > 0:
        for flag in contradictions.get("flags", [])[:2]:
            concerns.append(f"Contradiction: {flag['detail']}")

    # Explanation parts for display
    explanation_parts = _build_explanation_parts(
        breakdowns, composite, jd_intent, candidate_persona
    )

    return {
        "composite": round(composite, 3),
        "judge_breakdowns": breakdowns,
        "overall_assessment": overall,
        "key_drivers": drivers[:3],
        "concerns": concerns[:4],
        "explanation_parts": explanation_parts,
    }


def _judge_reason(
    key: str,
    score: float,
    level: str,
    judge_scores: dict[str, float],
    meta_judge: dict[str, Any] | None,
) -> str:
    """Generate a one-line reason for a judge's score."""
    if level == "strong":
        if score > 0.85:
            return f"Excellent alignment; top-tier match"
        elif key == "semantic":
            return "Resume text strongly resonates with JD requirements"
        elif key == "skills":
            return "Most required skills identified in resume"
        elif key == "experience":
            return "Experience level and domain match well"
        elif key == "education":
            return "Education background meets or exceeds requirements"
        elif key == "projects":
            return "Project portfolio demonstrates relevant capabilities"
        return "Strong signal"

    if level == "moderate":
        if key == "semantic":
            return "Partial thematic overlap; some areas align"
        elif key == "skills":
            return "Some skills match but several are absent"
        elif key == "experience":
            return "Partially relevant experience"
        elif key == "education":
            return "Education partially meets requirements"
        elif key == "projects":
            return "Some relevant projects, but coverage gaps exist"
        return "Moderate signal"

    # weak
    if key == "semantic":
        return "Limited thematic connection to JD"
    elif key == "skills":
        return "Most required skills not found in resume"
    elif key == "experience":
        return "Experience lacks required depth or domain"
    elif key == "education":
        return "Education does not meet stated requirements"
    elif key == "projects":
        return "No or insufficient project evidence"
    return "Weak signal"


def _build_explanation_parts(
    breakdowns: list[dict],
    composite: float,
    jd_intent: dict[str, Any] | None,
    candidate_persona: dict[str, Any] | None,
) -> list[str]:
    """Build ordered explanation fragments for display."""
    parts: list[str] = []

    # Opening: overall level
    if composite >= 0.7:
        parts.append(f"Overall strong match ({composite:.0%}).")
    elif composite >= 0.4:
        parts.append(f"Moderate overall match ({composite:.0%}).")
    else:
        parts.append(f"Limited overall match ({composite:.0%}).")

    # Top contributor
    best = max(breakdowns, key=lambda b: b["score"])
    worst = min(breakdowns, key=lambda b: b["score"])
    parts.append(f"Strongest dimension: {best['label']} ({best['score']:.0%}).")
    parts.append(f"Weakest dimension: {worst['label']} ({worst['score']:.0%}).")

    # Intent alignment
    if jd_intent and jd_intent.get("primary_intent"):
        parts.append(
            f"Role emphasizes {jd_intent['primary_intent']} "
            f"with {jd_intent.get('required_depth', 'hands-on')} depth."
        )

    # Persona alignment note
    if candidate_persona and candidate_persona.get("primary_role"):
        parts.append(
            f"Candidate profiled as {candidate_persona['primary_role']} "
            f"({candidate_persona.get('confidence', 0):.0%} confidence)."
        )

    return parts


def explain_contribution(
    judge_scores: dict[str, float],
) -> list[dict[str, Any]]:
    """Simpler entrypoint: return contribution% per judge sorted desc."""
    weight_map = {
        "semantic": 0.25, "skills": 0.25, "experience": 0.20,
        "education": 0.10, "projects": 0.20,
    }
    rows = []
    for key, score in judge_scores.items():
        w = weight_map.get(key, 0.15)
        rows.append({
            "dimension": JUDGE_META.get(key, {}).get("label", key),
            "score": round(score, 3),
            "weight": w,
            "contribution_pct": round(score * w * 100, 1),
        })
    rows.sort(key=lambda r: -r["contribution_pct"])
    return rows
