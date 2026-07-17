"""
Five independent judges that each evaluate one aspect of resume-JD fit.

Each judge receives structured resume data + JD enrichment and returns:
  - score: float in [0, 1]
  - evidence: list of supporting snippets from the resume
  - details: dict with judge-specific breakdown

The composite_score() function combines them with configured weights.
"""

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# ── Default weights (must sum to 1.0) ───────────────────────────────
JUDGE_WEIGHTS = {
    "semantic": 0.40,
    "skills": 0.25,
    "experience": 0.15,
    "education": 0.10,
    "projects": 0.10,
}

# ── Education tier detection ────────────────────────────────────────
TIER_1_UNIVERSITIES = {
    "iit", "indian institute of technology",
    "nit", "national institute of technology",
    "bits", "bits pilani",
    "iiit", "iiit hyderabad", "iiit bangalore",
    "mit", "stanford", "harvard", "oxford", "cambridge",
    "caltech", "eth zurich", "imperial college", "uc berkeley",
}

DEGREE_ORDER = {
    "phd": 5, "doctorate": 5, "ph.d": 5,
    "masters": 4, "master": 4, "ms": 4, "m.s": 4, "m.tech": 4, "mtech": 4, "m.sc": 4,
    "bachelors": 3, "bachelor": 3, "bs": 3, "b.s": 3, "b.tech": 3, "btech": 3, "b.sc": 3,
    "associate": 2, "diploma": 2,
    "high school": 1,
}


def _detect_education_level(edu_text: str) -> tuple[int, str, bool]:
    """
    Detect education level, tier-1 status, and degree name.

    Returns:
        (level_score, highest_degree, is_tier_1)
    """
    if not edu_text:
        return (0.0, "", False)

    lower = edu_text.lower()
    is_tier1 = any(tier in lower for tier in TIER_1_UNIVERSITIES)

    highest_level = 0
    highest_degree = ""
    for degree, level in DEGREE_ORDER.items():
        if degree in lower and level > highest_level:
            highest_level = level
            # Capitalize properly
            for word in edu_text.split():
                if word.lower().startswith(degree.rstrip(".")):
                    highest_degree = word
                    break
            if not highest_degree:
                highest_degree = degree.title()

    return (highest_level / 5.0, highest_degree, is_tier1)


# ═══════════════════════════════════════════════════════════════════
# Judge 1 — Semantic Similarity (40%)
# ═══════════════════════════════════════════════════════════════════

def semantic_judge(
    jd_text: str,
    resume_text: str,
    encoder=None,
    cross_encoder=None,
) -> dict[str, Any]:
    """
    Judge overall semantic relevance between entire JD and resume.

    Uses both bi-encoder cosine similarity and cross-encoder pair scoring.
    When models aren't available, estimates from text overlap.
    """
    import numpy as np

    if encoder is not None and cross_encoder is not None:
        # Bi-encoder: fast semantic signal
        jd_emb = encoder.encode_query(jd_text)
        resume_emb = encoder.encode_query(resume_text)
        cosine_sim = float(np.dot(jd_emb[0], resume_emb[0]))

        # Cross-encoder: deeper pairwise relevance
        ce_scores = cross_encoder.score_pairs([(jd_text, resume_text)])
        ce_score = ce_scores[0]

        # Blend: CE dominant (0.6) + cosine (0.4)
        score = 0.6 * ce_score + 0.4 * max(0, cosine_sim)
    else:
        # Fallback: simple word overlap estimate
        jd_words = set(jd_text.lower().split())
        resume_words = set(resume_text.lower().split())
        overlap = len(jd_words & resume_words)
        total = len(jd_words)
        score = overlap / max(total, 1) if total > 0 else 0.0
        score = min(score, 1.0)

    evidence: list[str] = []
    # Find shared key phrases as evidence
    shared_phrases = _find_shared_phrases(jd_text, resume_text, min_len=4)
    evidence = [f"Shared terminology: {', '.join(shared_phrases[:5])}"] if shared_phrases else []

    details: dict[str, Any] = {}
    if encoder:
        details["cosine_similarity"] = round(cosine_sim, 4)
        details["cross_encoder_score"] = round(ce_score, 4)

    return {
        "score": round(score, 4),
        "evidence": evidence[:3],
        "details": details,
    }


# ═══════════════════════════════════════════════════════════════════
# Judge 2 — Skills via Ontology (25%)
# ═══════════════════════════════════════════════════════════════════

def skill_judge(
    jd_enrichment: dict,
    resume_enrichment: dict,
    resume_profile=None,
) -> dict[str, Any]:
    """
    Judge skill coverage using knowledge graph v2 inference.

    Uses exact match + KG inference (e.g., BM25 + FAISS → Information Retrieval).
    When a StructuredProfile is available, uses typed entities for type-aware matching.
    """
    from app.analysis.knowledge_graph import get_coverage_v2

    # Build JD concept list
    jd_skills = set(s.lower() for s in jd_enrichment.get("skills", []))
    jd_concepts = set(c.lower() for c in jd_enrichment.get("concepts", []))
    jd_domains = set(d.lower() for d in jd_enrichment.get("domains", []))
    all_jd = list(jd_skills | jd_concepts | jd_domains)

    # Build resume entity list — use profile when available
    if resume_profile is not None:
        resume_entities = resume_profile.get_all_entity_names()
        # Add inferred concepts for richer matching
        resume_entities.extend(
            c.name.lower() for c in resume_profile.inferred_concepts
        )
    else:
        resume_skills = set(s.lower() for s in resume_enrichment.get("skills", []))
        resume_concepts = set(c.lower() for c in resume_enrichment.get("concepts", []))
        resume_domains = set(d.lower() for d in resume_enrichment.get("domains", []))
        resume_entities = list(resume_skills | resume_concepts | resume_domains)

    # Score via KG v2 (exact + inferred)
    score, details = get_coverage_v2(all_jd, resume_entities)

    # Build evidence
    evidence = []
    for skill in details["exact"][:5]:
        evidence.append(f"Direct match: {skill}")

    for im in details["inferred"][:3]:
        evidence.append(
            f"Covered via inference: {im['concept']} "
            f"(from {', '.join(im['evidence'][:3])})"
        )

    return {
        "score": round(score, 4),
        "evidence": evidence[:5],
        "details": {
            "exact_matches": details["exact_matches"],
            "inferred_matches": details["inferred_matches"],
            "jd_total": details["jd_total"],
            "gaps_count": details["gaps_count"],
        },
    }


# ═══════════════════════════════════════════════════════════════════
# Judge 3 — Experience Relevance (15%)
# ═══════════════════════════════════════════════════════════════════

def experience_judge(
    jd_enrichment: dict,
    resume_text: str,
    resume_parsed: dict | None = None,
    resume_profile=None,
) -> dict[str, Any]:
    """
    Judge experience relevance by evaluating work/research content.

    Uses StructuredProfile when available for richer experience data.
    """
    jd_domains = set(d.lower() for d in jd_enrichment.get("domains", []))
    jd_concepts = set(c.lower() for c in jd_enrichment.get("concepts", []))
    jd_all = jd_domains | jd_concepts

    # When profile is available, use its structured experience data
    if resume_profile is not None:
        exp = resume_profile.experience
        research_topics = resume_profile.research_topics
        leadership_roles = resume_profile.leadership_roles
        has_research = bool(research_topics) or exp.exp_type == "research"
        exp_years = exp.years
        seniority = exp.seniority or "mid"
    else:
        research_topics = []
        leadership_roles = []
        exp_years = resume_parsed.get("experience_years") if resume_parsed else None
        seniority = "mid"

    exp_text = resume_text
    if resume_parsed:
        sections = resume_parsed.get("sections", {})
        exp_parts = []
        for section in ("experience", "research", "projects"):
            if section in sections:
                exp_parts.append(sections[section])
        if exp_parts:
            exp_text = "\n".join(exp_parts)

    lower_exp = exp_text.lower()
    evidence: list[str] = []

    # 1. Research indicators
    research_signals = ["research", "thesis", "publication", "paper", "conference",
                        "experiment", "study", "investigated", "novel approach"]
    research_hits = sum(1 for s in research_signals if s in lower_exp)
    has_research = bool(research_topics) or research_hits >= 2 or (
        resume_profile and resume_profile.experience.exp_type == "research"
    )
    if has_research:
        evidence.append("Research experience detected")
    if research_topics:
        evidence.append(f"Research areas: {', '.join(research_topics[:3])}")

    # 2. Action verb density
    action_verbs = ["built", "developed", "designed", "implemented", "created",
                    "architected", "deployed", "optimized", "improved", "engineered"]
    verb_hits = sum(1 for v in action_verbs if re.search(rf"\b{v}\b", lower_exp))
    verb_density = verb_hits / max(len(action_verbs), 1)

    # 3. Domain alignment in experience text
    domain_hits = sum(1 for d in jd_all if d in lower_exp)
    domain_alignment = domain_hits / max(len(jd_all), 1) if jd_all else 0.5

    for d in list(jd_all)[:3]:
        if d in lower_exp:
            idx = lower_exp.find(d)
            start = max(0, idx - 40)
            end = min(len(lower_exp), idx + len(d) + 40)
            snippet = lower_exp[start:end].strip()
            evidence.append(f"Domain experience: ...{snippet}...")

    # 4. Experience years / seniority
    years_score = min(exp_years / 10.0, 1.0) if exp_years else 0.3

    # Seniority bonus
    seniority_order = {"entry": 0.25, "mid": 0.5, "senior": 0.75, "lead": 0.85, "principal": 1.0}
    seniority_score = seniority_order.get(seniority, 0.5)

    score = (
        0.25 * (0.5 if has_research else 0.0)
        + 0.15 * verb_density
        + 0.30 * domain_alignment
        + 0.15 * years_score
        + 0.15 * seniority_score
    )

    return {
        "score": round(min(score, 1.0), 4),
        "evidence": evidence[:5],
        "details": {
            "has_research": has_research,
            "verb_density": round(verb_density, 3),
            "domain_alignment": round(domain_alignment, 3),
            "experience_years": exp_years,
            "seniority": seniority,
        },
    }


# ═══════════════════════════════════════════════════════════════════
# Judge 4 — Education (10%)
# ═══════════════════════════════════════════════════════════════════

def education_judge(
    jd_text: str,
    resume_parsed: dict | None = None,
    resume_profile=None,
) -> dict[str, Any]:
    """
    Judge education level match.

    Uses StructuredProfile when available for structured education data.
    """
    if resume_profile is not None and resume_profile.education:
        edu = resume_profile.education
        level_score = 0.0
        if edu.level:
            degree_order = {"phd": 1.0, "doctorate": 1.0, "masters": 0.8, "mba": 0.8,
                           "bachelors": 0.6, "diploma": 0.4, "high_school": 0.2}
            level_score = degree_order.get(edu.level, 0.3)
        is_tier1 = edu.tier == "tier1" or (
            edu.institution
            and any(inst in edu.institution for inst in ["iit", "nit", "bits", "iiit", "mit", "stanford",
                                                          "harvard", "oxford", "cambridge", "caltech", "eth"])
        )
        highest_degree = edu.level
        if edu.field:
            highest_degree = f"{edu.level} in {edu.field}" if edu.level else edu.field
        if edu.institution and highest_degree:
            highest_degree += f" from {edu.institution}"
    elif resume_parsed:
        edu_text = resume_parsed.get("education", "") or resume_parsed.get("sections", {}).get("education", "")
        if not edu_text:
            return {"score": 0.3, "evidence": [], "details": {"reason": "No education section found"}}
        level_score, highest_degree, is_tier1 = _detect_education_level(edu_text)
    else:
        return {"score": 0.5, "evidence": ["No education data available"], "details": {}}

    evidence: list[str] = []
    if highest_degree:
        evidence.append(f"Degree: {highest_degree}")
    if is_tier1:
        evidence.append("Tier-1 institution detected")

    tier_bonus = 0.2 if is_tier1 else 0.0

    jd_lower = jd_text.lower()
    jd_requires_phd = "phd" in jd_lower or "doctorate" in jd_lower
    jd_requires_ms = "master" in jd_lower or "ms" in jd_lower or "m.s." in jd_lower

    requirement_met = True
    if jd_requires_phd and level_score < 1.0:
        requirement_met = False
    elif jd_requires_ms and level_score < 0.8:
        requirement_met = False

    req_score = 1.0 if requirement_met else 0.3
    score = 0.6 * level_score + 0.2 * tier_bonus + 0.2 * req_score

    return {
        "score": round(min(score, 1.0), 4),
        "evidence": evidence[:3],
        "details": {
            "level_score": round(level_score, 3),
            "highest_degree": highest_degree,
            "is_tier1": is_tier1,
            "requirement_met": requirement_met,
        },
    }


# ═══════════════════════════════════════════════════════════════════
# Judge 5 — Project Relevance (10%)
# ═══════════════════════════════════════════════════════════════════

def project_judge(
    jd_enrichment: dict,
    resume_text: str,
    resume_parsed: dict | None = None,
    resume_profile=None,
) -> dict[str, Any]:
    """
    Judge project relevance by extracting project descriptions and
    comparing their domains/tech against JD requirements.
    Uses StructuredProfile sections when available.
    """
    jd_domains = set(d.lower() for d in jd_enrichment.get("domains", []))
    jd_concepts = set(c.lower() for c in jd_enrichment.get("concepts", []))
    jd_skills = set(s.lower() for s in jd_enrichment.get("skills", []))
    jd_all = jd_domains | jd_concepts | jd_skills

    # Get project text — from profile or pattern
    project_text = ""
    if resume_profile is not None:
        proj_sections = resume_profile.get_sections_by_type("project")
        if proj_sections:
            project_text = "\n".join(s.content for s in proj_sections)
    if not project_text and resume_parsed:
        sections = resume_parsed.get("sections", {})
        project_text = sections.get("projects", "")
    if not project_text:
        match = re.search(
            r"(?:projects?|open\s*source|side\s*projects?)[:\n]+(.+?)(?:\n\n|\n(?:education|experience|skills)\b)",
            resume_text,
            re.IGNORECASE | re.DOTALL,
        )
        if match:
            project_text = match.group(1)

    if not project_text or len(project_text.strip()) < 10:
        return {"score": 0.3, "evidence": [], "details": {"reason": "No project section found"}}

    lower_proj = project_text.lower()

    # Score: what fraction of JD concepts appear in project text?
    hits = sum(1 for c in jd_all if c in lower_proj)
    score = hits / max(len(jd_all), 1) if jd_all else 0.5

    evidence: list[str] = []
    for concept in list(jd_all)[:5]:
        if concept in lower_proj:
            lines = project_text.split("\n")
            for line in lines:
                if concept in line.lower():
                    evidence.append(f"Project: {line.strip()[:120]}")
                    break

    return {
        "score": round(min(score, 1.0), 4),
        "evidence": evidence[:5],
        "details": {
            "concept_hits": hits,
            "jd_total_concepts": len(jd_all),
        },
    }


# ═══════════════════════════════════════════════════════════════════
# Evidence collector
# ═══════════════════════════════════════════════════════════════════

def collect_evidence(all_judge_results: list[dict], resume_text: str) -> dict:
    """
    Collect and organize evidence from all judges into a structured format
    for the explanation generator.

    Returns:
        {
            "strengths": [{"skill": "...", "evidence": "..."}, ...],
            "gaps": [{"skill": "...", "level": "missing"}, ...],
            "overall": "..."
        }
    """
    strengths: list[dict] = []
    gaps: list[dict] = []

    for result in all_judge_results:
        for ev in result.get("evidence", []):
            strengths.append({
                "evidence": ev,
                "source": result.get("judge_name", "unknown"),
            })

        details = result.get("details", {})

        # Check skill judge for gaps
        if "jd_total" in details and details["jd_total"] > 0:
            exact = details.get("exact_matches", 0)
            total = details["jd_total"]
            if exact < total:
                gaps.append({
                    "detail": f"Missing {total - exact} of {total} required skill concepts",
                    "level": "missing" if exact == 0 else "moderate",
                })

    return {
        "strengths": strengths[:8],
        "gaps": gaps[:4],
    }


# ═══════════════════════════════════════════════════════════════════
# Composite scorer
# ═══════════════════════════════════════════════════════════════════

def composite_score(
    judge_results: list[dict],
    weights: dict[str, float] | None = None,
) -> tuple[float, list[dict]]:
    """
    Combine judge results into a weighted final score.

    Each judge result: {"score": float, "evidence": [...], "details": {...}}
    The list should be in order: [semantic, skill, experience, education, projects]

    Returns:
        (final_score, enriched_judge_results)
    """
    w = weights or JUDGE_WEIGHTS
    judge_names = ["semantic", "skills", "experience", "education", "projects"]

    total = 0.0
    weight_sum = 0.0
    enriched = []

    for i, result in enumerate(judge_results):
        name = judge_names[i] if i < len(judge_names) else f"judge_{i}"
        weight = w.get(name, 0.1)
        score = result.get("score", 0.0) * weight
        total += score
        weight_sum += weight
        enriched.append({
            "name": name,
            "weight": weight,
            **result,
        })

    final_score = total / max(weight_sum, 0.01)

    # Confidence estimate: variance across judges
    scores = [r.get("score", 0.0) for r in judge_results]
    if len(scores) > 1:
        mean = sum(scores) / len(scores)
        variance = sum((s - mean) ** 2 for s in scores) / len(scores)
        confidence = max(0.0, 1.0 - variance * 3)  # Low variance = high confidence
    else:
        confidence = 0.8

    return round(final_score, 4), enriched


# ── Helpers ─────────────────────────────────────────────────────────

def _find_shared_phrases(text_a: str, text_b: str, min_len: int = 4) -> list[str]:
    """Find n-grams shared between two texts."""
    a_words = text_a.lower().split()
    shared: set[str] = set()
    for i in range(len(a_words) - min_len + 1):
        phrase = " ".join(a_words[i:i + min_len])
        if phrase in text_b.lower():
            shared.add(phrase)
    return list(shared)
