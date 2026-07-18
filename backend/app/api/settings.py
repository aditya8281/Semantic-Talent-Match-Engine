"""
Settings API — runtime configuration and Ollama LLM management.

Endpoints:
  GET  /api/settings          — current runtime settings
  PUT  /api/settings          — update runtime settings (persisted to JSON)
  GET  /api/settings/llm      — list available Ollama models + current LLM state
  POST /api/settings/llm/pull — pull model via Ollama
  POST /api/settings/llm/use  — activate a different LLM model (Ollama or transformers)
"""

from __future__ import annotations

import json
import logging
import os
import threading
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import settings as startup_settings

logger = logging.getLogger(__name__)

router = APIRouter()

# ── Settings persistence ──────────────────────────────────────────────────────
SETTINGS_FILE = Path("data/settings.json")

DEFAULT_SETTINGS: dict[str, Any] = {
    "use_local_llm": True,
    "llm_backend": "transformers",
    "llm_model": "Qwen/Qwen2.5-1.5B-Instruct",
    "ollama_model": "",
    "top_k_retrieve": 100,
    "top_k_rerank": 10,
}

_lock = threading.Lock()

# In-memory cache (written on GET, reloaded on each GET)
_runtime_settings: dict[str, Any] = {}


def _load_settings() -> dict[str, Any]:
    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE) as f:
                return json.load(f)
        except Exception as exc:
            logger.warning("Failed to load settings.json: %s", exc)
    return dict(DEFAULT_SETTINGS)


def _save_settings(s: dict[str, Any]) -> None:
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(SETTINGS_FILE, "w") as f:
        json.dump(s, f, indent=2)


def get_runtime_settings() -> dict[str, Any]:
    with _lock:
        if not _runtime_settings:
            _runtime_settings.update(_load_settings())
        return dict(_runtime_settings)


def _update_runtime_settings(**kw: Any) -> dict[str, Any]:
    with _lock:
        s = _load_settings()
        s.update(kw)
        _save_settings(s)
        _runtime_settings.clear()
        _runtime_settings.update(s)
        return dict(s)


# ── Ollama connection ─────────────────────────────────────────────────────────

# Try these hosts in order — makes it work in Docker (host.docker.internal)
# and local dev (localhost) without manual config.
_OLLAMA_HOSTS = [
    os.environ.get("OLLAMA_HOST", ""),
    "http://localhost:11434",
    "http://host.docker.internal:11434",
    "http://172.17.0.1:11434",
]
_OLLAMA_HOSTS = [h for h in _OLLAMA_HOSTS if h]

_active_ollama_host: str | None = None


def _discover_ollama() -> str | None:
    """Find a reachable Ollama host, cache for the session."""
    global _active_ollama_host
    if _active_ollama_host:
        return _active_ollama_host
    import httpx
    for host in _OLLAMA_HOSTS:
        try:
            r = httpx.get(f"{host}/api/tags", timeout=2.0)
            if r.status_code == 200:
                _active_ollama_host = host
                return host
        except Exception:
            continue
    return None


def _ollama_available() -> bool:
    return _discover_ollama() is not None


class OllamaClient:
    """Thin wrapper around the Ollama REST API with automatic host discovery."""

    def __init__(self) -> None:
        self._host = _discover_ollama()

    @property
    def host(self) -> str:
        if not self._host:
            raise RuntimeError("Ollama not reachable")
        return self._host

    def list_models(self) -> list[dict[str, Any]]:
        import httpx
        r = httpx.get(f"{self.host}/api/tags", timeout=5.0)
        if r.status_code != 200:
            return []
        data = r.json()
        return [
            {
                "name": m["name"],
                "size": _fmt_bytes(m.get("size", 0)),
                "modified": m.get("modified_at", ""),
            }
            for m in data.get("models", [])
        ]

    def pull(self, name: str) -> dict[str, Any]:
        import httpx
        r = httpx.post(
            f"{self.host}/api/pull",
            json={"name": name},
            timeout=600.0,
        )
        if r.status_code != 200:
            return {"ok": False, "error": f"ollama pull failed ({r.status_code}): {r.text[:200]}"}
        return {"ok": True, "model": name}

    def generate(self, model: str, prompt: str, temperature: float = 0.3) -> str:
        import httpx
        r = httpx.post(
            f"{self.host}/api/generate",
            json={"model": model, "prompt": prompt, "temperature": temperature, "stream": False},
            timeout=60.0,
        )
        if r.status_code != 200:
            raise RuntimeError(f"Ollama generate error {r.status_code}: {r.text[:200]}")
        return r.json().get("response", "")

    def chat(self, model: str, messages: list[dict[str, str]], temperature: float = 0.7) -> dict[str, Any]:
        import httpx
        r = httpx.post(
            f"{self.host}/api/chat",
            json={"model": model, "messages": messages, "temperature": temperature, "stream": False},
            timeout=120.0,
        )
        if r.status_code != 200:
            raise RuntimeError(f"Ollama chat error {r.status_code}: {r.text[:200]}")
        return r.json()


def _fmt_bytes(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}TB"


# ── Endpoints ─────────────────────────────────────────────────────────────────


@router.get("/settings")
async def get_settings() -> dict[str, Any]:
    """Return current runtime overrides merged with startup defaults."""
    rs = get_runtime_settings()
    # Show all startup settings with runtime overrides applied
    result: dict[str, Any] = {
        # Startup defaults
        "embedding_model": startup_settings.embedding_model,
        "cross_encoder_model": startup_settings.cross_encoder_model,
        "faiss_index_path": startup_settings.faiss_index_path,
        "faiss_index_type": startup_settings.faiss_index_type,
        "host": startup_settings.host,
        "port": startup_settings.port,
        "log_level": startup_settings.log_level,
        "random_seed": startup_settings.random_seed,
        "ce_timeout_ms": startup_settings.ce_timeout_ms,
        "db_pool_max": startup_settings.db_pool_max,
        # Runtime-tweakable (merged)
        "use_local_llm": rs.get("use_local_llm", startup_settings.use_local_llm),
        "llm_backend": rs.get("llm_backend", "transformers"),
        "llm_model": rs.get("llm_model", startup_settings.llm_model),
        "ollama_model": rs.get("ollama_model", ""),
        "top_k_retrieve": rs.get("top_k_retrieve", startup_settings.top_k_retrieve),
        "top_k_rerank": rs.get("top_k_rerank", startup_settings.top_k_rerank),
        "bm25_k1": rs.get("bm25_k1", startup_settings.bm25_k1),
        "bm25_b": rs.get("bm25_b", startup_settings.bm25_b),
        "bm25_delta": rs.get("bm25_delta", startup_settings.bm25_delta),
        "ce_batch_size": rs.get("ce_batch_size", startup_settings.ce_batch_size),
        "cors_origins": rs.get("cors_origins", startup_settings.cors_origins),
    }
    return result


class SettingsUpdate(BaseModel):
    use_local_llm: bool | None = None
    llm_backend: str | None = None
    llm_model: str | None = None
    ollama_model: str | None = None
    top_k_retrieve: int | None = None
    top_k_rerank: int | None = None


@router.put("/settings")
async def update_settings(body: SettingsUpdate) -> dict[str, Any]:
    """Update runtime settings. Persisted to data/settings.json."""
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        return get_runtime_settings()
    _update_runtime_settings(**updates)
    logger.info("Settings updated: %s", updates)
    return get_runtime_settings()


# ── LLM endpoints ─────────────────────────────────────────────────────────────


@router.get("/settings/llm")
async def llm_status() -> dict[str, Any]:
    """Check Ollama availability and list installed models."""
    available = _ollama_available()
    models = OllamaClient().list_models() if available else []
    rs = get_runtime_settings()
    return {
        "ollama_available": available,
        "installed_models": models,
        "current_backend": rs.get("llm_backend", "transformers"),
        "current_model": rs.get("llm_model", startup_settings.llm_model),
        "ollama_model": rs.get("ollama_model", ""),
        "use_local_llm": rs.get("use_local_llm", startup_settings.use_local_llm),
    }


class PullRequest(BaseModel):
    name: str


@router.post("/settings/llm/pull")
async def pull_model(body: PullRequest) -> dict[str, Any]:
    """Pull an Ollama model by name (e.g. 'qwen3:8b', 'llama3.2:3b')."""
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Model name is required")
    if not _ollama_available():
        raise HTTPException(status_code=503, detail="Ollama is not running")
    result = OllamaClient().pull(name)
    if not result.get("ok"):
        raise HTTPException(status_code=500, detail=result.get("error", "Pull failed"))
    return result


class UseModelRequest(BaseModel):
    backend: str = "ollama"  # "ollama" or "transformers"
    model: str = ""


@router.post("/settings/llm/use")
async def use_model(body: UseModelRequest) -> dict[str, Any]:
    """Switch the active LLM model. Backend='ollama' uses Ollama; 'transformers' uses HuggingFace."""
    if body.backend not in ("ollama", "transformers"):
        raise HTTPException(status_code=400, detail="backend must be 'ollama' or 'transformers'")
    if body.backend == "transformers" and not body.model:
        model = startup_settings.llm_model
    else:
        model = body.model
    _update_runtime_settings(
        llm_backend=body.backend,
        llm_model=model,
        use_local_llm=True,
    )
    return {
        "ok": True,
        "backend": body.backend,
        "model": model,
        "note": "Settings saved. The explain endpoint will use the new model on next request.",
    }
