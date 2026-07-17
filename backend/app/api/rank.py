from fastapi import APIRouter, HTTPException
from app.models.schemas import RankRequest, RankResponse, CandidateResult
from app.reranking.ranker import ResumeRanker
from app.models.database import get_db

router = APIRouter()
_ranker: ResumeRanker | None = None


def init_rank(ranker: ResumeRanker) -> None:
    global _ranker
    _ranker = ranker


@router.post("/rank", response_model=RankResponse)
async def rank(request: RankRequest):
    if _ranker is None:
        raise HTTPException(status_code=503, detail="Models not loaded")

    db = get_db()
    placeholders = ",".join("?" for _ in request.resume_ids)
    rows = db.execute(
        f"SELECT id, category, skills, education, experience, certifications, projects, cleaned_text FROM resumes WHERE id IN ({placeholders})",
        request.resume_ids,
    ).fetchall()

    candidates = []
    for row in rows:
        candidates.append({
            "resume_id": row["id"],
            "category": row["category"],
            "score": 0.0,  # will be set by ranker
            "skills": row["skills"] or "",
            "education": row["education"] or "",
            "experience": row["experience"] or "",
            "cleaned_text": row["cleaned_text"] or "",
        })

    ranked = _ranker.rerank(request.job_description, candidates, top_k=request.top_k)
    return RankResponse(
        results=[
            CandidateResult(
                resume_id=r.get("resume_id", ""),
                category=r.get("category", ""),
                score=r.get("score", 0.0),
                rank=r.get("rank", 0),
                skills=r.get("skills", ""),
                education=r.get("education", ""),
                experience=r.get("experience", ""),
                experience_years=r.get("_experience_years"),
            )
            for r in ranked
        ]
    )
