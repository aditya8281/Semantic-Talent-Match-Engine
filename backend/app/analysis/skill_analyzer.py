"""
Skill Maturity Analyzer — determines depth, evidence, and confidence per skill.

For each skill in a candidate's profile, analyzes:
  - How many projects/experiences mention it (frequency)
  - What sections it appears in (context diversity)
  - Whether it's claimed vs demonstrated
  - Estimated proficiency level based on usage patterns

Output: per-skill maturity record with level, evidence, and confidence.
"""

import logging
from collections import Counter

from app.understanding.schemas import StructuredProfile, TypedEntity

logger = logging.getLogger(__name__)

LEVEL_THRESHOLDS = {
    "beginner": (0, 1),      # 0-1 mentions
    "intermediate": (2, 4),   # 2-4 mentions
    "advanced": (5, 9),       # 5-9 mentions
    "expert": (10, float("inf")),  # 10+
}

SECTION_WEIGHTS = {
    "project": 2.0,     # project use counts double
    "experience": 2.0,   # experience use counts double
    "skills": 1.0,       # listed in skills section = baseline
    "education": 0.5,    # academic context = less weight
    "research": 1.5,     # research use counts 1.5x
    "summary": 0.3,      # just mentioned in summary
}

DIVERSITY_BONUS = 0.1  # bonus per distinct section type a skill appears in


def analyze_skill_maturity(
    profile: StructuredProfile,
) -> dict[str, dict]:
    """Analyze maturity for every skill/framework/language/tool in the profile.

    Returns:
        {skill_name: {
            "level": "beginner|intermediate|advanced|expert",
            "frequency": int,
            "evidence": [str],  # section context snippets
            "section_types": [str],
            "confidence": float (0-1),
        }}
    """
    # Collect all entity names from the profile
    all_entities = []
    for etype in ("skill", "language", "framework", "library", "tool", "database", "cloud", "platform"):
        all_entities.extend(profile.entities.get(etype, []))

    # Count mentions in each section
    mention_counter: Counter = Counter()
    section_evidence: dict[str, list[str]] = {}
    section_types: dict[str, set[str]] = {}

    # Scan each section for entity mentions
    for section in profile.sections:
        content_lower = section.content.lower()
        for entity in all_entities:
            name = entity.name.lower()
            if name in content_lower:
                mention_counter[name] += 1
                section_evidence.setdefault(name, [])
                section_types.setdefault(name, set())
                section_evidence[name].append(section.heading or section.type)
                section_types[name].add(section.type)

    # Also check experience info
    exp = profile.experience
    if exp and exp.roles:
        for role in exp.roles:
            role_lower = role.lower()
            for entity in all_entities:
                name = entity.name.lower()
                if name in role_lower:
                    mention_counter[name] += 2  # role mention = strong signal

    # Assign maturity levels
    maturity: dict[str, dict] = {}
    for entity in all_entities:
        name = entity.name.lower()
        if name in maturity:
            continue  # already processed

        freq = mention_counter.get(name, 0)
        evidence = section_evidence.get(name, [])
        types = list(section_types.get(name, set()))

        # Level based on frequency + section weight
        weighted_freq = freq
        for stype in types:
            weighted_freq += SECTION_WEIGHTS.get(stype, 1.0) - 0.5  # small bonus per section type

        level = "beginner"
        for lvl, (lo, hi) in LEVEL_THRESHOLDS.items():
            if lo <= weighted_freq <= hi:
                level = lvl
                break
            if weighted_freq > 10:
                level = "expert"

        # Confidence based on frequency + diversity
        diversity_factor = 1.0 + len(types) * DIVERSITY_BONUS
        confidence = min(freq / 10.0 * diversity_factor, 0.98)
        if freq == 0:
            confidence = 0.3  # claimed but unverified

        maturity[name] = {
            "level": level,
            "frequency": freq,
            "evidence": list(set(evidence))[:5],
            "section_types": types,
            "confidence": round(confidence, 2),
        }

    return maturity


def get_skill_breakdown(profile: StructuredProfile) -> list[dict]:
    """Get a flat list of skill maturity records sorted by confidence desc."""
    maturity = analyze_skill_maturity(profile)
    rows = []
    for name, info in maturity.items():
        rows.append({"name": name, **info})
    rows.sort(key=lambda r: -r["confidence"])
    return rows


def get_top_skills(profile: StructuredProfile, top_k: int = 10) -> list[dict]:
    """Get the highest-confidence skills with their maturity info."""
    rows = get_skill_breakdown(profile)
    return rows[:top_k]
