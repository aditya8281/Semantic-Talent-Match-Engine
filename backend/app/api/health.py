from fastapi import APIRouter
from app.models.schemas import HealthResponse
from app.embedding.index import FAISSIndex
from app.explanation.local_llm import LocalLLMExplainer

router = APIRouter()

# Set by main.py during startup
_index: FAISSIndex | None = None
_llm: LocalLLMExplainer | None = None


def init_health(index: FAISSIndex, llm: LocalLLMExplainer | None = None) -> None:
    global _index, _llm
    _index = index
    _llm = llm


@router.get("/health", response_model=HealthResponse)
async def get_health():
    return HealthResponse(
        status="ok",
        models_loaded=_index is not None and _index.size() > 0,
        index_size=_index.size() if _index else 0,
        llm_available=_llm is not None and _llm.is_loaded,
    )
