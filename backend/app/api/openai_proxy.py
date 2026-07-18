"""
OpenAI-compatible API proxy — routes /v1/* requests to Ollama.

Makes the backend act as a drop-in OpenAI API replacement when Ollama
is configured, so tools (Continue, Open WebUI, Cursor, scripts) can
point at http://localhost:8000/v1 instead of http://localhost:11434/v1.

Endpoints:
  GET  /v1/models             — list available models from Ollama
  POST /v1/chat/completions   — proxy chat completion to Ollama
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.api.settings import _ollama_available, get_runtime_settings, OllamaClient

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/v1/models")
async def list_models() -> dict[str, Any]:
    """List models available via Ollama, in OpenAI /v1/models format."""
    if not _ollama_available():
        raise HTTPException(status_code=503, detail="Ollama is not running")
    client = OllamaClient()
    models = client.list_models()
    return {
        "object": "list",
        "data": [
            {
                "id": m["name"],
                "object": "model",
                "created": 0,
                "owned_by": "ollama",
            }
            for m in models
        ],
    }


class ChatMessage(BaseModel):
    role: str = "user"
    content: str = ""


class ChatRequest(BaseModel):
    model: str = ""
    messages: list[ChatMessage] = []
    temperature: float = 0.7
    stream: bool = False


class ChatChoice(BaseModel):
    index: int = 0
    message: ChatMessage
    finish_reason: str = "stop"


class ChatResponse(BaseModel):
    id: str = "chatcmpl-1"
    object: str = "chat.completion"
    created: int = 0
    model: str = ""
    choices: list[ChatChoice] = []


@router.post("/v1/chat/completions")
async def chat_completions(body: ChatRequest) -> ChatResponse:
    """Proxy chat completion to Ollama, returning OpenAI-format response."""
    if not _ollama_available():
        raise HTTPException(status_code=503, detail="Ollama is not running")

    rs = get_runtime_settings()
    model = body.model or rs.get("ollama_model") or rs.get("llm_model", "")
    if not model:
        raise HTTPException(status_code=400, detail="No model specified or configured")

    client = OllamaClient()
    messages = [{"role": m.role, "content": m.content} for m in body.messages]

    try:
        result = client.chat(model, messages, temperature=body.temperature)
        reply = result.get("message", {}).get("content", "")
        return ChatResponse(
            model=model,
            choices=[
                ChatChoice(
                    message=ChatMessage(role="assistant", content=reply),
                )
            ],
        )
    except Exception as exc:
        logger.warning("Ollama chat failed: %s", exc)
        raise HTTPException(status_code=502, detail=f"Ollama error: {exc}")
