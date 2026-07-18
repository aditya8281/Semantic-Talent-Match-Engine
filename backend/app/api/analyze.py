import logging

from fastapi import APIRouter, HTTPException, File, Form, UploadFile

from app.embedding.encoder import TextEncoder
from app.reranking.cross_encoder import CrossEncoderScorer
from app.reranking.batched_ce import BatchedCEScorer
from app.analysis.pdf_extractor import PdfExtractor
from app.analysis.parser import ResumeParser
from app.judges import (
    semantic_judge, skill_judge, experience_judge,
    education_judge, project_judge, composite_score, collect_evidence,
    compute_meta_score,
)
from app.enrichment.enricher import ResumeEnricher
from app.analysis.intent import IntentClassifier
from app.analysis.tech_normalizer import normalize_skill_set
from app.analysis.skill_analyzer import analyze_skill_maturity
from app.analysis.project_scorer import score_full
from app.analysis.contradiction import get_contradiction_summary
from app.analysis.completeness import score_completeness
from app.explanation.breakdown import breakdown_judge_scores
from app.scoring.adaptive import compute_adaptive_score
from app.scoring.evidence_graph import build_evidence_graph
from app.scoring.recommend import generate_recommendations
from app.scoring.self_eval import self_evaluate
from app.knowledge.capability_inferrer import (
    infer_capabilities,
    build_source_map,
)
from app.knowledge.jd_profile import build_jd_profile
logger = logging.getLogger(__name__)

router = APIRouter()

_encoder: TextEncoder | None = None
_cross_encoder: CrossEncoderScorer | BatchedCEScorer | None = None
_enricher: ResumeEnricher | None = None
_extractor = None  # AIExtractor, set in init_analyze
_intent_classifier = IntentClassifier()  # stateless, shared

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def init_analyze(
    encoder: TextEncoder,
    cross_encoder: CrossEncoderScorer | BatchedCEScorer,
    llm=None,
) -> None:
    global _encoder, _cross_encoder, _enricher, _extractor
    _encoder = encoder
    _cross_encoder = cross_encoder
    _enricher = ResumeEnricher()
    # Wire AI Understanding layer
    from app.understanding.extractor import AIExtractor
    _extractor = AIExtractor(llm=llm)


def _analyze_single(resume_text: str, job_description: str) -> dict:
    """Core analysis logic using 5 judges + AI Understanding Layer."""
    # Enrich both texts
    jd_enrichment = ResumeEnricher.enrich_jd(job_description, _enricher)
    resume_enrichment = _enricher.enrich(resume_text)

    # Simple parse for experience/education
    from app.analysis.parser import ResumeParser
    parsed = ResumeParser.parse(resume_text)
    exp_years = parsed.get("experience_years")
    edu_level = parsed.get("education_level")
    has_degree = parsed.get("has_degree")

    quick_parsed = {
        "sections": parsed.get("sections", {}),
        "experience_years": exp_years,
        "education": parsed.get("education", ""),
    }

    # Try to get structured profile from AI Understanding layer
    resume_profile = None
    if _extractor:
        try:
            resume_profile = _extractor.extract(resume_text)
            # Run KG inference on profile entities
            if resume_profile and resume_profile.get_all_entity_names():
                from app.analysis.knowledge_graph import infer_concepts
                inferred = infer_concepts(resume_profile.get_all_entity_names())
                resume_profile.inferred_concepts = inferred
        except Exception as exc:
            logger.warning("AI understanding extraction failed: %s", exc)

    # ── Phase 1b: Capability Inference (evidence-weighted) ─────
    inferred_capabilities = None
    if resume_profile:
        try:
            from app.knowledge.capability_inferrer import (
                infer_capabilities,
                build_source_map,
            )
            source_map = build_source_map(resume_profile)
            entity_names = resume_profile.get_all_entity_names()
            inferred_capabilities = infer_capabilities(
                entity_names=entity_names,
                entity_source_map=source_map,
                kg_inferred_concepts=resume_profile.inferred_concepts,
                section_types=[s.type for s in resume_profile.sections if s.type],
            )
        except Exception as exc:
            logger.warning("Capability inference failed: %s", exc)

    # Classify JD intent
    jd_intent = _intent_classifier.classify(job_description)

    # ── Phase 1c: JD Profile with Implicit Expectations ────────
    jd_profile = None
    try:
        from app.knowledge.jd_profile import build_jd_profile
        jd_profile = build_jd_profile(job_description, intent_classifier=_intent_classifier)
    except Exception as exc:
        logger.warning("JD profile build failed: %s", exc)
        jd_profile = jd_intent.to_dict() if jd_intent else None

    # Extract candidate persona from profile
    candidate_persona = None
    if resume_profile and resume_profile.persona:
        p = resume_profile.persona
        candidate_persona = {
            "primary_role": p.primary_role,
            "secondary_roles": p.secondary_roles,
            "experience_level": p.experience_level,
            "core_domains": p.core_domains,
            "strengths": p.strengths,
            "career_focus": p.career_focus,
            "confidence": p.confidence,
        }

    # ── Phase 2: Depth Analysis (requires profile) ───────────────
    skill_maturity = None
    project_importance = None
    contradictions = None
    if resume_profile:
        try:
            skill_maturity = analyze_skill_maturity(resume_profile)
        except Exception as exc:
            logger.warning("Skill maturity analysis failed: %s", exc)
        try:
            project_importance = score_full(resume_profile)
        except Exception as exc:
            logger.warning("Project scoring failed: %s", exc)
        try:
            contradictions = get_contradiction_summary(resume_profile)
        except Exception as exc:
            logger.warning("Contradiction detection failed: %s", exc)

    # ── Phase 3: Completeness (works on raw text + parsed) ─────────
    try:
        completeness = score_completeness(resume_text, quick_parsed)
    except Exception as exc:
        logger.warning("Completeness scoring failed: %s", exc)
        completeness = None

    # ── Run all 5 judges (pass profile when available) ────────────
    sem = semantic_judge(job_description, resume_text, _encoder, _cross_encoder)
    skl = skill_judge(jd_enrichment, resume_enrichment, resume_profile=resume_profile)
    exp = experience_judge(jd_enrichment, resume_text, quick_parsed, resume_profile=resume_profile)
    edu = education_judge(job_description, quick_parsed, resume_profile=resume_profile)
    proj = project_judge(jd_enrichment, resume_text, quick_parsed, resume_profile=resume_profile)

    judge_results = [sem, skl, exp, edu, proj]

    # Composite — weighted average
    display_score, enriched = composite_score(judge_results)

    # Meta judge — archetype-aware calibration
    meta = compute_meta_score(judge_results)
    meta_score = meta["score"]
    # Use meta score as primary, blend for stability
    display_score = meta_score

    # ── Phase 4: Adaptive scoring ─────────────────────────────────
    jd_role = jd_intent.role_type if jd_intent else None
    jd_primary = jd_intent.primary_intent if jd_intent else None
    judge_scores_dict = {
        "semantic": sem["score"],
        "skills": skl["score"],
        "experience": exp["score"],
        "education": edu["score"],
        "projects": proj["score"],
    }
    try:
        adaptive = compute_adaptive_score(
            judge_scores=judge_scores_dict,
            role_type=jd_role,
            primary_intent=jd_primary,
        )
    except Exception as exc:
        logger.warning("Adaptive scoring failed: %s", exc)
        adaptive = None

    # Evidence graph
    try:
        evidence_graph = build_evidence_graph(
            resume_text=resume_text,
            resume_profile=resume_profile,
            skill_maturity=skill_maturity,
            project_importance=project_importance,
            contradictions=contradictions,
            candidate_persona=candidate_persona,
            jd_intent=jd_intent.to_dict() if jd_intent else None,
        )
    except Exception as exc:
        logger.warning("Evidence graph build failed: %s", exc)
        evidence_graph = None

    try:
        score_breakdown = breakdown_judge_scores(
            judge_scores=judge_scores_dict,
            meta_judge=meta,
            candidate_persona=candidate_persona,
            jd_intent=jd_intent.to_dict() if jd_intent else None,
            skill_maturity=skill_maturity,
            project_importance=project_importance,
            contradictions=contradictions,
        )
    except Exception as exc:
        logger.warning("Score breakdown failed: %s", exc)
        score_breakdown = None

    # ── Phase 5: Self-evaluation ──────────────────────────────────
    try:
        evaluation = self_evaluate(
            judge_scores=judge_scores_dict,
            candidate_persona=candidate_persona,
            jd_intent=jd_intent.to_dict() if jd_intent else None,
            contradictions=contradictions,
            skill_maturity=skill_maturity,
            project_importance=project_importance,
        )
    except Exception as exc:
        logger.warning("Self-evaluation failed: %s", exc)
        evaluation = None

    # Collect evidence
    evidence = collect_evidence(enriched, resume_text)

    # Build explanation from evidence
    strengths = evidence.get("strengths", [])
    gaps = evidence.get("gaps", [])

    if display_score >= 0.7:
        label = "strong"
    elif display_score >= 0.4:
        label = "moderate"
    else:
        label = "limited"

    # List matched skills from the skill judge
    skl_details = skl.get("details", {})
    skl_evidence = skl.get("evidence", [])
    matched_skills = []
    for ev in skl_evidence:
        if ev.startswith("Direct match"):
            skill_name = ev.replace("Direct match: ", "")
            matched_skills.append(skill_name)
        elif ev.startswith("Covered via inference") or ev.startswith("Covered via ontology"):
            # Extract the skill name
            parts = ev.split(" → ")
            if len(parts) >= 2:
                skill_name = parts[0].replace("Covered via ontology: ", "")
                matched_skills.append(skill_name)

    # Gaps from skill judge
    skill_gaps = []
    exact = skl_details.get("exact_matches", 0)
    jd_total = skl_details.get("jd_total", 0)
    if jd_total > exact:
        skill_gaps.append(f"Missing {jd_total - exact} of {jd_total} required skill concepts")

    # ── Phase 5: Recommendations ──────────────────────────────────
    try:
        recommendations = generate_recommendations(
            missing_skills=skill_gaps,
            existing_skills=matched_skills,
            candidate_persona=candidate_persona,
            skill_maturity=skill_maturity,
            project_importance=project_importance,
        )
    except Exception as exc:
        logger.warning("Recommendations failed: %s", exc)
        recommendations = None

    # Extra evidence-driven data
    related_skills = []
    for ev in skl_evidence:
        if ev.startswith("Covered via ontology"):
            related_skills.append(ev)

    # Build explanation
    evidence_lines = []
    if strengths:
        ev_texts = [s["evidence"] for s in strengths[:4]]
        evidence_lines.append(
            f"The candidate demonstrates {', '.join(ev_texts[:2]).lower()}."
        )
        if len(ev_texts) > 2:
            evidence_lines.append(f"Additional evidence: {', '.join(ev_texts[2:4]).lower()}.")
    evidence_lines.append(
        f"Overall {label} match ({int(display_score * 100)}%)."
    )

    # Skill-level breakdown for frontend
    skill_breakdown = []
    skill_judge_ev = skl.get("evidence", [])
    for ev in skill_judge_ev:
        skill_breakdown.append(ev)

    # Build level-based gap assessment
    # Classify each gap area
    gap_assessment = []
    if gaps:
        for g in gaps:
            level = g.get("level", "missing")
            gap_assessment.append({
                "detail": g.get("detail", ""),
                "level": level,
            })

    return {
        "score": display_score,
        "matched_skills": matched_skills[:12],
        "related_skills": related_skills[:8] if related_skills else None,
        "gaps": skill_gaps[:12],
        "skill_breakdown": skill_breakdown[:8],
        "judge_scores": judge_scores_dict,
        "meta_judge": {
            "archetype": meta["archetype"],
            "archetype_description": meta["archetype_description"],
            "confidence": meta["confidence"],
            "base_score": meta["base_score"],
            "suggestion": meta["suggestion"],
        },
        "candidate_persona": candidate_persona,
        "jd_intent": jd_intent.to_dict(),
        "skill_maturity": skill_maturity,
        "project_importance": project_importance,
        "contradictions": contradictions,
        "completeness": completeness,
        "score_breakdown": score_breakdown,
        "adaptive_scoring": adaptive,
        "evidence_graph": evidence_graph,
        "evaluation": evaluation,
        "recommendations": recommendations,
        "inferred_capabilities": inferred_capabilities,
        "jd_profile": jd_profile,
        "suggestions": _generate_suggestions(display_score, enriched, resume_enrichment),
        "explanation": " ".join(evidence_lines),
        "experience_years": exp_years,
        "education_level": edu_level,
        "has_degree": has_degree,
        "confidence": {
            "persona": candidate_persona["confidence"] if candidate_persona else None,
            "jd_intent": jd_intent.confidence if jd_intent else None,
            "meta_judge": meta.get("confidence"),
            "completeness": completeness["score"] if completeness else None,
            "adaptive_composite": adaptive["composite"] if adaptive else None,
        },
    }


def _generate_suggestions(score: float, judge_results: list[dict], enrichment: dict) -> list[str]:
    """Generate improvement suggestions from judge results."""
    suggestions: list[str] = []

    skill_result = judge_results[1] if len(judge_results) > 1 else {}
    exp_result = judge_results[2] if len(judge_results) > 2 else {}
    edu_result = judge_results[3] if len(judge_results) > 3 else {}
    proj_result = judge_results[4] if len(judge_results) > 4 else {}

    skl_details = skill_result.get("details", {})
    exp_details = exp_result.get("details", {})

    # Skill gap suggestion
    jd_total = skl_details.get("jd_total", 0)
    exact = skl_details.get("exact_matches", 0)
    if jd_total > exact:
        suggestions.append(
            f"Highlight experience with {jd_total - exact} missing skill areas "
            f"identified in the job description."
        )

    # Research suggestion
    if not exp_details.get("has_research"):
        suggestions.append(
            "Consider emphasizing research projects or published work "
            "if available — the role values research experience."
        )

    # Education suggestion
    edu_details = edu_result.get("details", {})
    if not edu_details.get("requirement_met", True):
        suggestions.append(
            "The job description mentions specific education requirements — "
            "highlight relevant coursework or certifications if applicable."
        )

    # Project suggestion
    proj_details = proj_result.get("details", {})
    if proj_details.get("concept_hits", 0) == 0:
        suggestions.append(
            "Add project descriptions that demonstrate domain-relevant work — "
            "projects are a strong signal for this role."
        )

    # Score-based strategy
    if score >= 0.8:
        suggestions.append(
            "Strong overall match! Emphasize your work in the matched areas "
            "with concrete metrics and outcomes."
        )
    elif score >= 0.5:
        suggestions.append(
            "Decent alignment. Focus on filling the identified gaps through "
            "side projects, certifications, or highlighting transferable skills."
        )
    else:
        suggestions.append(
            "Limited alignment with this specific role. Consider targeting "
            "positions that better match your existing skill profile."
        )

    return suggestions[:6]


def _extract_resume_text(resume: UploadFile, pdf_bytes: bytes) -> str:
    """Validate file type and extract text from PDF bytes."""
    if not resume.filename or not resume.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail=f"'{resume.filename}' is not a PDF")

    if len(pdf_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail=f"'{resume.filename}' exceeds 10 MB")

    if len(pdf_bytes) == 0:
        raise HTTPException(status_code=400, detail=f"'{resume.filename}' is empty")

    try:
        text = PdfExtractor.extract(pdf_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"'{resume.filename}': {e}") from e

    if len(text.strip()) < 20:
        raise HTTPException(
            status_code=400,
            detail=f"'{resume.filename}' text too short ({len(text.strip())} chars). Check PDF content.",
        )

    return text


@router.post("/analyze")
async def analyze(
    resume: UploadFile = File(...),
    job_description: str = Form(...),
):
    if _encoder is None or _cross_encoder is None:
        raise HTTPException(status_code=503, detail="Models not loaded")

    if not job_description.strip():
        raise HTTPException(status_code=400, detail="Job description is required")
    if len(job_description) > 10000:
        raise HTTPException(status_code=400, detail="Job description too long (max 10k chars)")

    try:
        pdf_bytes = await resume.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read uploaded file: {e}") from e

    resume_text = _extract_resume_text(resume, pdf_bytes)
    return _analyze_single(resume_text, job_description)


@router.post("/analyze/batch")
async def analyze_batch(
    resumes: list[UploadFile] = File(...),
    job_description: str = Form(...),
):
    if _encoder is None or _cross_encoder is None:
        raise HTTPException(status_code=503, detail="Models not loaded")

    if not job_description.strip():
        raise HTTPException(status_code=400, detail="Job description is required")
    if len(job_description) > 10000:
        raise HTTPException(status_code=400, detail="Job description too long (max 10k chars)")
    if not resumes:
        raise HTTPException(status_code=400, detail="At least one resume PDF is required")
    if len(resumes) > 50:
        raise HTTPException(status_code=400, detail="Maximum 50 resumes per batch")

    results: list[dict] = []
    errors: list[dict] = []

    for resume in resumes:
        try:
            pdf_bytes = await resume.read()
            resume_text = _extract_resume_text(resume, pdf_bytes)
            result = _analyze_single(resume_text, job_description)
            results.append({
                "filename": resume.filename,
                **result,
            })
        except HTTPException as e:
            errors.append({
                "filename": resume.filename,
                "error": e.detail,
            })
            logger.warning("Skipped '%s': %s", resume.filename, e.detail)
        except Exception as e:
            errors.append({
                "filename": resume.filename,
                "error": str(e),
            })
            logger.error("Failed to process '%s': %s", resume.filename, e)

    # Sort by score descending
    results.sort(key=lambda r: r["score"], reverse=True)
    for i, r in enumerate(results):
        r["rank"] = i + 1

    return {
        "results": results,
        "errors": errors,
        "total": len(results),
        "failed": len(errors),
    }
