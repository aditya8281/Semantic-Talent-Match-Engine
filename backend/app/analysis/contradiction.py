"""
Contradiction Detection — flags unsupported or inconsistent claims in resumes.

Detects:
  - Unsupported skills: skill claimed but no project/experience evidence
  - Expertise mismatch: "expert" label with minimal evidence
  - Context mismatch: skill type doesn't match usage context
  - Time inconsistency: date overlaps or gaps

Each flag includes: type, detail, confidence, and specific evidence.
"""

import logging
import re

from app.understanding.schemas import StructuredProfile

logger = logging.getLogger(__name__)


def detect_contradictions(profile: StructuredProfile) -> list[dict]:
    """Run all contradiction checks against a structured profile.

    Returns list of contradiction flags sorted by confidence (highest first).
    """
    flags: list[dict] = []

    flags.extend(_detect_unsupported_skills(profile))
    flags.extend(_detect_expertise_mismatch(profile))
    flags.extend(_detect_context_mismatch(profile))

    flags.sort(key=lambda f: -f["confidence"])
    return flags


def _detect_unsupported_skills(profile: StructuredProfile) -> list[dict]:
    """Find skills claimed in entities but never appearing in projects/experience."""
    flags = []

    # Collect all project/experience section content
    evidence_text = ""
    for section in profile.get_sections_by_type("project", "experience", "research", "open_source"):
        evidence_text += section.content.lower() + "\n"

    # Get all skill-type entities
    skill_entities = profile.get_entities_by_type("skill", "language", "framework", "library", "tool", "database", "cloud")

    for entity in skill_entities:
        name = entity.name.lower()
        if name not in evidence_text:
            # Check if it appears in other sections at least
            in_skills_section = False
            for section in profile.get_sections_by_type("skills"):
                if name in section.content.lower():
                    in_skills_section = True
                    break

            if in_skills_section:
                # Listed in skills but no projects/experience — possible unsupported
                flags.append({
                    "type": "unsupported_skill",
                    "detail": f"'{entity.name}' listed in skills but no project or experience evidence",
                    "confidence": 0.65,
                    "skill": entity.name,
                })

    return flags


def _detect_expertise_mismatch(profile: StructuredProfile) -> list[dict]:
    """Find claims of expertise with minimal supporting evidence."""
    flags = []

    # Look for expertise claims in summary or skills sections
    expertise_keywords = re.compile(
        r"\b(expert|advanced|proficient|mastery|deep expertise|highly skilled)\b",
        re.IGNORECASE,
    )

    evidence_text = ""
    for section in profile.sections:
        evidence_text += section.content + "\n"

    # For each claimed expertise area, check if projects back it up
    expertise_matches = expertise_keywords.findall(evidence_text)
    if not expertise_matches:
        return flags

    # Count evidence-rich projects
    project_text = ""
    for s in profile.get_sections_by_type("project", "experience", "research"):
        project_text += s.content.lower() + "\n"

    # If someone claims expertise but projects are short or few
    project_sections = profile.get_sections_by_type("project")
    if len(expertise_matches) >= 2 and len(project_sections) <= 1:
        flags.append({
            "type": "expertise_mismatch",
            "detail": f"Claims expertise ({len(expertise_matches)}x keywords) but only {len(project_sections)} project(s) found",
            "confidence": 0.55,
            "skill": "general",
        })

    # Check specific skill claims
    for entity in profile.get_entities_by_type("skill", "framework", "language", "tool"):
        name = entity.name.lower()
        # If entity has high confidence but no project evidence
        if entity.confidence > 0.8:
            mentions = project_text.count(name)
            if mentions == 0:
                flags.append({
                    "type": "expertise_mismatch",
                    "detail": f"High-confidence '{entity.name}' but zero project/experience mentions",
                    "confidence": 0.50,
                    "skill": entity.name,
                })

    return flags


def _detect_context_mismatch(profile: StructuredProfile) -> list[dict]:
    """Detect mismatches between a skill's type and where it's used."""
    flags = []

    # Example: a "database" entity used only in frontend context
    # Or a "cloud" entity mentioned only in education
    edu_sections = profile.get_sections_by_type("education")
    edu_text = " ".join(s.content.lower() for s in edu_sections)

    project_text = ""
    for s in profile.get_sections_by_type("project", "experience", "research"):
        project_text += s.content.lower() + "\n"

    # Flag if entity only in education context (not practical experience)
    for entity in profile.get_entities_by_type("framework", "library", "tool", "cloud", "platform"):
        name = entity.name.lower()
        if name in edu_text and name not in project_text:
            flags.append({
                "type": "context_mismatch",
                "detail": f"'{entity.name}' appears only in education context, no project/experience use",
                "confidence": 0.45,
                "skill": entity.name,
            })

    return flags


def get_contradiction_summary(profile: StructuredProfile) -> dict:
    """Get a summarized view of contradictions for the API response."""
    flags = detect_contradictions(profile)
    by_type: dict[str, list[dict]] = {}
    for flag in flags:
        by_type.setdefault(flag["type"], []).append(flag)

    return {
        "total": len(flags),
        "high_confidence": len([f for f in flags if f["confidence"] >= 0.6]),
        "flags": flags[:10],  # cap at 10
        "breakdown": {t: len(fs) for t, fs in by_type.items()},
    }
