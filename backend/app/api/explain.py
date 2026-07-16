from fastapi import APIRouter, HTTPException
from app.models.schemas import ExplainRequest, ExplainResponse
from app.models.database import get_db
from app.explanation.template import TemplateExplainer
from app.explanation.local_llm import LocalLLMExplainer
from app.config import settings
import logging

logger = logging.getLogger(__name__)

router = APIRouter()
_template_explainer = TemplateExplainer()
_llm_explainer: LocalLLMExplainer | None = None


def init_explain(llm: LocalLLMExplainer | None = None) -> None:
    global _llm_explainer
    _llm_explainer = llm


@router.post("/explain", response_model=ExplainResponse)
async def explain(request: ExplainRequest):
    db = get_db()
    row = db.execute(
        "SELECT * FROM resumes WHERE id = ?", (request.resume_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Resume {request.resume_id} not found")

    resume = dict(row)

    # Use LLM if available and configured, else template
    if settings.use_local_llm and _llm_explainer and _llm_explainer.is_loaded:
        try:
            result = _llm_explainer.explain(request.job_description, resume, request.score)
            return ExplainResponse(**result)
        except Exception as e:
            logger.warning("LLM explanation failed, falling back to template: %s", e)

    result = _template_explainer.explain(request.job_description, resume, request.score)
    return ExplainResponse(**result)
