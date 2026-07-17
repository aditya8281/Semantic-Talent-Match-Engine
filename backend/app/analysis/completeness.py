"""
Resume Completeness Scorer — evaluates how complete and well-structured a resume is.

Scoring dimensions:
  - Section coverage: are key sections (education, experience, skills, projects) present?
  - Content depth: does each section have substantive content?
  - Contact info: is name, email, phone/location present?
  - Quantification: are numbers, metrics, or outcomes mentioned?
  - Action verbs: does experience use strong action verbs?
  - Consistency: no obvious formatting gaps or minimal sections

Output: 0-1 completeness score with per-dimension breakdowns.
"""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# ── Key sections to check ───────────────────────────────────────────────
REQUIRED_SECTIONS: dict[str, float] = {
    "experience": 3.0,
    "education": 2.0,
    "skills": 2.0,
}

BONUS_SECTIONS: dict[str, float] = {
    "summary": 1.5,
    "projects": 1.5,
    "certifications": 1.0,
    "publications": 1.0,
    "languages": 0.5,
    "volunteer": 0.5,
}

SECTION_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("experience", re.compile(r"(?im)^(experience|work history|employment|work experience|professional experience)")),
    ("education", re.compile(r"(?im)^(education|academic|academic background|educational)")),
    ("skills", re.compile(r"(?im)^(skills|technical skills|core competencies|expertise|technologies)")),
    ("summary", re.compile(r"(?im)^(summary|profile|professional summary|about me|objective)")),
    ("projects", re.compile(r"(?im)^(projects|project experience|key projects|personal projects)")),
    ("certifications", re.compile(r"(?im)^(certifications|certificates|licenses|licensures)")),
    ("publications", re.compile(r"(?im)^(publications|papers|research|thesis)")),
    ("languages", re.compile(r"(?im)^(languages|spoken languages)")),
    ("volunteer", re.compile(r"(?im)^(volunteer|volunteering|community service)")),
]

ACTION_VERBS: set[str] = {
    "achieved", "built", "created", "designed", "developed", "implemented",
    "improved", "increased", "reduced", "led", "managed", "delivered",
    "deployed", "architected", "optimized", "automated", "launched",
    "established", "engineered", "configured", "migrated", "integrated",
    "spearheaded", "transformed", "scaled", "streamlined", "mentored",
    "negotiated", "coordinated", "drove", "generated", "pioneered",
    "reshaped", "unified", "accelerated", "championed",
}

CONTACT_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("email", re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")),
    ("phone", re.compile(r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}")),
    ("linkedin", re.compile(r"(?i)linkedin\.com/in/")),
    ("github", re.compile(r"(?i)github\.com/")),
]

QUANTIFICATION_PATTERN = re.compile(
    r"\d+[%x]|improved|reduced|increased|accelerated|"
    r"\d+x speedup|\d+ms latency|\d+% [a-z]+|"
    r"\$[\d,]+(?:[kmb])?|[0-9]+ (?:user|customer|client|employee|team)",
    re.IGNORECASE,
)


def score_completeness(resume_text: str, parsed: dict | None = None) -> dict:
    """Score resume completeness on multiple dimensions.

    Args:
        resume_text: Raw resume text.
        parsed: Optional pre-parsed dict with sections, experience_years, etc.

    Returns:
        {
            "score": float (0-1),
            "dimensions": {name: {score, max, detail}},
            "missing_sections": [str],
            "strengths": [str],
            "improvements": [str],
        }
    """
    sections = _detect_sections(resume_text)
    lower = resume_text.lower()

    total_max = 0.0
    total_score = 0.0
    dimensions: dict[str, dict] = {}

    # ── 1. Section coverage (40%) ──────────────────────────────────
    sec_score = 0.0
    sec_max = sum(REQUIRED_SECTIONS.values()) + sum(BONUS_SECTIONS.values())

    present_required = 0
    for sec_name, weight in REQUIRED_SECTIONS.items():
        if sec_name in sections:
            sec_score += weight
            present_required += 1

    present_bonus = 0
    missing: list[str] = []
    for sec_name, weight in BONUS_SECTIONS.items():
        if sec_name in sections:
            sec_score += weight
            present_bonus += 1
        else:
            missing.append(sec_name)

    dimensions["section_coverage"] = {
        "score": round(sec_score / sec_max, 3),
        "max": 1.0,
        "detail": f"{present_required}/{len(REQUIRED_SECTIONS)} required + {present_bonus}/{len(BONUS_SECTIONS)} bonus sections",
    }
    total_max += 1.0
    total_score += min(sec_score / sec_max, 1.0)

    # ── 2. Content depth (25%) ─────────────────────────────────────
    depth_total = 0.0
    depth_count = 0
    for sec_name, content in sections.items():
        lines = content.strip().split("\n")
        word_count = len(content.split())
        bullet_count = sum(1 for l in lines if l.strip().startswith(("-", "•", "*", "·")))

        sec_max_points = 2.0
        sec_points = 0.0
        if word_count > 20:
            sec_points += 0.5
        if word_count > 50:
            sec_points += 0.5
        if bullet_count >= 2:
            sec_points += 0.5
        if bullet_count >= 5:
            sec_points += 0.5

        depth_total += sec_points
        depth_count += sec_max_points

    depth_score = depth_total / depth_count if depth_count > 0 else 0.0
    dimensions["content_depth"] = {
        "score": round(depth_score, 3),
        "max": 1.0,
        "detail": f"Avg {depth_total:.1f}/{depth_count/2:.0f} sections have substantive bullet points"
        if depth_count > 0 else "No sections detected",
    }
    total_max += 1.0
    total_score += depth_score

    # ── 3. Contact info (15%) ──────────────────────────────────────
    contact_score = 0.0
    contact_max = len(CONTACT_PATTERNS)
    found_contact = []
    for name, pattern in CONTACT_PATTERNS:
        if pattern.search(resume_text):
            contact_score += 1.0
            found_contact.append(name)

    contact_pct = contact_score / contact_max if contact_max > 0 else 0.0
    dimensions["contact_info"] = {
        "score": round(contact_pct, 3),
        "max": 1.0,
        "detail": f"Found: {', '.join(found_contact) if found_contact else 'none detected'}",
    }
    total_max += 1.0
    total_score += contact_pct

    # ── 4. Quantification (10%) ────────────────────────────────────
    quant_matches = QUANTIFICATION_PATTERN.findall(resume_text)
    quant_score = min(len(quant_matches) * 0.15, 1.0)
    dimensions["quantification"] = {
        "score": round(quant_score, 3),
        "max": 1.0,
        "detail": f"{len(quant_matches)} quantified metrics/outcomes found"
        if quant_matches else "No quantified achievements detected",
    }
    total_max += 1.0
    total_score += quant_score

    # ── 5. Action verbs (10%) ──────────────────────────────────────
    verb_matches = [v for v in ACTION_VERBS if v in lower]
    verb_score = min(len(verb_matches) * 0.08, 1.0)
    dimensions["action_verbs"] = {
        "score": round(verb_score, 3),
        "max": 1.0,
        "detail": f"{len(verb_matches)} strong action verbs used"
        if verb_matches else "Few or no action verbs detected",
    }
    total_max += 1.0
    total_score += verb_score

    # Composite
    composite = total_score / total_max if total_max > 0 else 0.0
    composite = max(0.0, min(1.0, composite))

    # Strengths & improvements
    strengths = []
    improvements = []

    if present_required == len(REQUIRED_SECTIONS):
        strengths.append("All key sections (experience, education, skills) present")
    else:
        improvements.append(
            f"Add missing section: {', '.join(k for k in REQUIRED_SECTIONS if k not in sections)}"
        )

    if len(verb_matches) >= 3:
        strengths.append(f"Uses {len(verb_matches)} action verbs throughout")
    elif len(verb_matches) < 2:
        improvements.append("Use more action verbs (led, built, improved, etc.)")

    if quant_matches:
        strengths.append(f"{len(quant_matches)} quantified achievements")
    else:
        improvements.append("Add quantified outcomes (% improvements, scale, impact)")

    if len(missing) <= 3:
        improvements.append(f"Consider adding: {', '.join(missing[:3])}")
    else:
        pass

    # Filter empty improvements
    improvements = [i for i in improvements if i]

    return {
        "score": round(composite, 3),
        "dimensions": dimensions,
        "missing_sections": missing,
        "contact_found": found_contact,
        "strengths": strengths[:5],
        "improvements": improvements[:5],
    }


def _detect_sections(text: str) -> dict[str, str]:
    """Split resume text into named sections using heading patterns."""
    lines = text.split("\n")
    sections: dict[str, str] = {}
    current_section: str | None = None
    current_lines: list[str] = []

    for line in lines:
        matched = False
        for sec_name, pattern in SECTION_PATTERNS:
            if pattern.match(line):
                if current_section and current_lines:
                    sections[current_section] = "\n".join(current_lines).strip()
                current_section = sec_name
                current_lines = []
                matched = True
                break

        if matched:
            continue

        if current_section:
            current_lines.append(line)

    # Last section
    if current_section and current_lines:
        sections[current_section] = "\n".join(current_lines).strip()

    return sections
