from fastapi import APIRouter
from app.models.schemas import HealthResponse
from app.embedding.index import FAISSIndex
from app.explanation.local_llm import LocalLLMExplainer
from app.reranking.batched_ce import BatchedCEScorer
from app.api.settings import get_runtime_settings

router = APIRouter()

# Set by main.py during startup
_index: FAISSIndex | None = None
_llm: LocalLLMExplainer | None = None
_scorer: BatchedCEScorer | None = None


def init_health(
    index: FAISSIndex,
    llm: LocalLLMExplainer | None = None,
    scorer: BatchedCEScorer | None = None,
) -> None:
    global _index, _llm, _scorer
    _index = index
    _llm = llm
    _scorer = scorer


@router.get("/health", response_model=HealthResponse)
async def get_health():
    cb_info = {}
    if _scorer is not None:
        cb_info["circuit_state"] = _scorer.circuit_state
        cb_info["circuit_failures"] = _scorer.circuit_failures

    # Check runtime settings — LLM may be enabled via settings page
    # even if it wasn't initialized at startup.
    rs = get_runtime_settings()
    llm_enabled = rs.get("use_local_llm", False)
    llm_loaded = _llm is not None and _llm.is_loaded

    return HealthResponse(
        status="ok",
        models_loaded=_index is not None and _index.size() > 0,
        index_size=_index.size() if _index else 0,
        llm_available=llm_enabled or llm_loaded,
        circuit_breaker=cb_info or None,
    )
