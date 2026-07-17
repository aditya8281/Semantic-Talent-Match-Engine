"""
Resume chunker: splits a resume into section-level chunks for multi-vector retrieval.

Each resume produces 1-N chunks depending on which sections are present.
Chunks are embedded independently so queries match against the most
relevant section rather than against a full-text blob.
"""

import logging

from app.analysis.parser import ResumeParser

logger = logging.getLogger(__name__)

# Section weights used during scoring aggregation.
# Experience and skills matter more than certifications or education.
SECTION_WEIGHTS: dict[str, float] = {
    "summary": 0.10,
    "experience": 0.40,
    "skills": 0.30,
    "education": 0.10,
    "certifications": 0.05,
    "projects": 0.05,
}

# Section keys we index
INDEXED_SECTIONS = {"experience", "skills", "education", "certifications", "projects"}


def chunk_resume(
    resume_id: str,
    raw_text: str,
) -> list[dict]:
    """
    Parse a resume and produce indexed chunks.

    Each chunk has:
      - resume_id: parent resume ID
      - section: section name (experience, skills, education, ...)
      - text: section content (non-empty, cleaned for embedding)
      - weight: scoring weight for aggregation

    Sections with empty or too-short text (<10 chars) are skipped.
    """
    parsed = ResumeParser.parse(raw_text)
    sections = parsed.get("sections", {})

    chunks: list[dict] = []
    for section_name in INDEXED_SECTIONS:
        text = sections.get(section_name, "").strip()
        if len(text) < 10:
            continue
        weight = SECTION_WEIGHTS.get(section_name, 0.05)
        chunks.append({
            "resume_id": resume_id,
            "section": section_name,
            "text": text,
            "weight": weight,
        })

    # Fallback: if no indexed sections found, create a "full" chunk
    if not chunks:
        text = raw_text.strip()
        if len(text) >= 10:
            chunks.append({
                "resume_id": resume_id,
                "section": "full",
                "text": text,
                "weight": 1.0,
            })

    logger.debug("Chunked %s into %d sections", resume_id, len(chunks))
    return chunks


def aggregate_section_scores(
    chunk_scores: list[tuple[str, str, float]],
    top_k: int = 10,
) -> list[dict]:
    """
    Aggregate per-chunk scores back to per-resume scores.

    Input: list of (resume_id, section, score) tuples from FAISS search.
    Output: sorted list of {resume_id, score, section_scores, top_section} dicts.

    Uses weighted sum per resume, weighted by SECTION_WEIGHTS.
    """
    resume_scores: dict[str, float] = {}
    resume_sections: dict[str, dict[str, float]] = {}

    for rid, section, score in chunk_scores:
        weight = SECTION_WEIGHTS.get(section, 0.05)
        resume_scores[rid] = resume_scores.get(rid, 0.0) + score * weight
        if rid not in resume_sections:
            resume_sections[rid] = {}
        # Track best score per section
        curr = resume_sections[rid].get(section, 0.0)
        if score > curr:
            resume_sections[rid][section] = score

    sorted_resumes = sorted(resume_scores.items(), key=lambda x: x[1], reverse=True)

    results = []
    for rid, agg_score in sorted_resumes[:top_k]:
        sections = resume_sections.get(rid, {})
        top_section = max(sections, key=lambda s: sections[s]) if sections else "unknown"
        results.append({
            "resume_id": rid,
            "score": agg_score,
            "section_scores": sections,
            "top_section": top_section,
        })

    return results
