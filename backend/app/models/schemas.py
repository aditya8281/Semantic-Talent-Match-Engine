from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    job_description: str = Field(..., min_length=10, max_length=5000)
    top_k: int = Field(default=10, ge=1, le=50)


class CandidateResult(BaseModel):
    resume_id: str
    category: str
    score: float = Field(..., ge=0.0, le=1.0)
    rank: int = Field(..., ge=1)
    skills: str = ""
    education: str = ""
    experience: str = ""
    experience_years: float | None = None


class SearchResponse(BaseModel):
    query_id: str
    results: list[CandidateResult]
    latency_ms: float


class RankRequest(BaseModel):
    job_description: str = Field(..., min_length=10, max_length=5000)
    resume_ids: list[str] = Field(..., min_length=1, max_length=100)
    top_k: int = Field(default=10, ge=1, le=50)


class RankResponse(BaseModel):
    results: list[CandidateResult]


class ExplainRequest(BaseModel):
    job_description: str = Field(..., min_length=10, max_length=5000)
    resume_id: str
    score: float = Field(..., ge=0.0, le=1.0)


class ExplainResponse(BaseModel):
    explanation: str
    key_strengths: list[str]
    key_gaps: list[str]


class HealthResponse(BaseModel):
    status: str
    models_loaded: bool = False
    index_size: int = 0
    llm_available: bool = False
    circuit_breaker: dict | None = None
