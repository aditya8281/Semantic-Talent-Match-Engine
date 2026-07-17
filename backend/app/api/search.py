import time
import uuid
from fastapi import APIRouter, HTTPException
from app.models.schemas import SearchRequest, SearchResponse, CandidateResult
from app.retrieval.retriever import ResumeRetriever
from app.reranking.ranker import ResumeRanker

router = APIRouter()

_retriever: ResumeRetriever | None = None
_ranker: ResumeRanker | None = None


def init_search(retriever: ResumeRetriever, ranker: ResumeRanker) -> None:
    global _retriever, _ranker
    _retriever = retriever
    _ranker = ranker


@router.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    if _retriever is None or _ranker is None:
        raise HTTPException(status_code=503, detail="Models not loaded")
    start = time.time()
    try:
        candidates = _retriever.retrieve(request.job_description, top_k=100)
        ranked = _ranker.rerank(request.job_description, candidates, top_k=request.top_k)
        latency = (time.time() - start) * 1000
        return SearchResponse(
            query_id=str(uuid.uuid4()),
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
            ],
            latency_ms=round(latency, 2),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
