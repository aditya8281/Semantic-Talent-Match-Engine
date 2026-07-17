import logging

import numpy as np
from fastapi import APIRouter, HTTPException, File, Form, UploadFile

from app.embedding.encoder import TextEncoder
from app.reranking.cross_encoder import CrossEncoderScorer
from app.reranking.batched_ce import BatchedCEScorer
from app.data.cleaner import TextCleaner
from app.analysis.pdf_extractor import PdfExtractor
from app.analysis.parser import ResumeParser
from app.analysis.skill_matcher import SkillMatcher, SuggestionGenerator
logger = logging.getLogger(__name__)

router = APIRouter()

_encoder: TextEncoder | None = None
_cross_encoder: CrossEncoderScorer | BatchedCEScorer | None = None

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def init_analyze(
    encoder: TextEncoder,
    cross_encoder: CrossEncoderScorer | BatchedCEScorer,
) -> None:
    global _encoder, _cross_encoder
    _encoder = encoder
    _cross_encoder = cross_encoder


def _analyze_single(resume_text: str, job_description: str) -> dict:
    """Core analysis logic reused by both single and batch endpoints."""
    cleaner = TextCleaner()
    cleaned_resume = cleaner._normalize(resume_text)
    cleaned_jd = cleaner._normalize(job_description)

    # Embedding similarity
    resume_emb = _encoder.encode_query(cleaned_resume)
    jd_emb = _encoder.encode_query(cleaned_jd)
    cosine_sim = float(np.dot(resume_emb[0], jd_emb[0]))

    # Cross-encoder score
    ce_scores = _cross_encoder.score_pairs([(job_description, resume_text)])
    ce_score = ce_scores[0]

    # Skill matching with graph
    matched, gaps, extras, related = SkillMatcher.match(resume_text, job_description)
    skill_ratio = SkillMatcher.skill_match_ratio(matched, gaps, related)

    # Composite score
    composite = round(0.5 * ce_score + 0.3 * cosine_sim + 0.2 * skill_ratio, 4)

    # Structured resume parsing
    parsed = ResumeParser.parse(resume_text)
    exp_years = parsed.get("experience_years")
    edu_level = parsed.get("education_level")
    has_degree = parsed.get("has_degree")

    # Suggestions with enriched context
    suggestions = SuggestionGenerator.generate(
        matched, gaps, extras, composite,
        related_skills=related,
        experience_years=exp_years,
    )

    # Explanation
    if composite >= 0.7:
        label = "strong"
    elif composite >= 0.4:
        label = "moderate"
    else:
        label = "limited"

    lines = [
        f"Resume shows {label} alignment with this position "
        f"(overall match: {int(composite * 100)}%).",
    ]
    if exp_years is not None:
        lines.append(f"Detected approximately {exp_years} years of professional experience.")
    if edu_level:
        lines.append(f"Education level: {edu_level.title()}")
    if related:
        lines.append(
            f"Matches {len(matched)} of {len(matched) + len(related) + len(gaps)} key "
            f"skill areas (plus {len(related)} related matches)."
        )
    else:
        lines.append(
            f"Matches {len(matched)} of {len(matched) + len(gaps)} key skill "
            f"areas identified in the job description."
        )

    explanation = " ".join(lines)

    return {
        "score": composite,
        "matched_skills": matched[:12],
        "related_skills": related[:8] if related else None,
        "gaps": gaps[:12],
        "suggestions": suggestions[:6],
        "explanation": explanation,
        "experience_years": exp_years,
        "education_level": edu_level,
        "has_degree": has_degree,
    }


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
