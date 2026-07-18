"""
Semantic Talent Match Engine — FastAPI application.

Startup pipeline:
  1. Load embedding model (SentenceTransformer)
  2. Build or load FAISS dense index
  3. Build BM25 sparse index for hybrid search
  4. Load cross-encoder for reranking
  5. Wire retriever + ranker with JD analysis
  6. Optional: lazy-load local LLM for explanations
"""

import json
import logging
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.models.database import get_db, close_db
from app.data.loader import DatasetResolver
from app.data.cleaner import TextCleaner
from app.data.dataset import generate_job_descriptions
from app.embedding.encoder import TextEncoder
from app.embedding.index import FAISSIndex
from app.retrieval.retriever import ResumeRetriever
from app.retrieval.bm25 import BM25Index
from app.reranking.cross_encoder import CrossEncoderScorer
from app.reranking.batched_ce import BatchedCEScorer
from app.reranking.ranker import ResumeRanker
from app.explanation.local_llm import LocalLLMExplainer
from app.enrichment.enricher import ResumeEnricher, enrich_all_resumes
from app.api import health, search, rank, explain, analyze as analyze_api, settings as settings_api, openai_proxy
from app.api.rate_limiter import RateLimiterMiddleware
from app.cleanup import release_thread_resources


class _JSONFormatter(logging.Formatter):
    """Structured JSON logging for production ingestion."""
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps({
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "module": record.module,
            "line": record.lineno,
        })


_handler = logging.StreamHandler(sys.stdout)
_handler.setFormatter(_JSONFormatter())
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    handlers=[_handler],
    force=True,
)
logger = logging.getLogger(__name__)

# Global state
encoder: TextEncoder | None = None
index: FAISSIndex | None = None
bm25: BM25Index | None = None
retriever: ResumeRetriever | None = None
ranker: ResumeRanker | None = None
scorer: BatchedCEScorer | None = None  # batched cross-encoder
llm: LocalLLMExplainer | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: load models, build indices, seed DB. Shutdown: close connections."""
    global encoder, index, bm25, retriever, ranker, scorer, llm
    logger.info("Starting Semantic Talent Match Engine...")

    # 1. Load embedding model
    encoder = TextEncoder(settings.embedding_model)
    encoder.load()

    # 2. Load or build FAISS dense index
    index = FAISSIndex()
    if not index.load(settings.faiss_index_path, settings.resume_ids_path):
        logger.info("Building FAISS index from dataset...")
        _build_and_save_index(encoder, index)

    # 3. Build BM25 sparse index for hybrid search
    bm25 = BM25Index(
        k1=settings.bm25_k1,
        b=settings.bm25_b,
        delta=settings.bm25_delta,
    )
    _build_bm25_index(bm25)

    # 4. Load cross-encoder with batched inference
    raw_scorer = CrossEncoderScorer(settings.cross_encoder_model)
    raw_scorer.load()
    scorer = BatchedCEScorer(
        raw_scorer._model,
        max_batch_size=settings.ce_batch_size,
        max_wait_ms=50.0,
        timeout_ms=settings.ce_timeout_ms,
    )

    # 5. Wire up retriever with hybrid + JD analysis support
    retriever = ResumeRetriever(
        encoder=encoder,
        dense_index=index,
        bm25_index=bm25,
        use_hybrid=True,
        rrf_k=60,
    )

    # 6. Wire up ranker (encoder + scorer passed for judges)
    ranker = ResumeRanker(scorer, encoder)

    # 7. Optional: lazy-load local LLM
    if settings.use_local_llm:
        llm = LocalLLMExplainer(settings.llm_model)
        # Note: LLM loaded on first /explain call, not at startup

    # 8. Enrich all resumes at startup
    logger.info("Enriching resumes…")
    try:
        db = get_db()
        enricher = ResumeEnricher(llm if llm and llm.is_loaded else None)
        enriched_count = enrich_all_resumes(db, enricher)
        if enriched_count > 0:
            logger.info("Enriched %d new resumes", enriched_count)
        else:
            logger.info("All resumes already enriched")
    except Exception as exc:
        logger.warning("Resume enrichment skipped: %s", exc)

    # 8b. AI Understanding: extract structured profiles for all resumes
    logger.info("Running AI Understanding layer…")
    try:
        from app.understanding.extractor import AIExtractor
        from app.understanding.storage import save_profile, load_profile
        ai = AIExtractor(llm=llm if llm and llm.is_loaded else None)
        db = get_db()
        rows = db.execute(
            "SELECT id, cleaned_text FROM resumes WHERE cleaned_text IS NOT NULL AND cleaned_text != ''"
        ).fetchall()
        extracted_count = 0
        for row in rows:
            existing = load_profile(db, row["id"])
            if existing is not None:
                continue
            try:
                profile = ai.extract(row["cleaned_text"])
                if profile.get_all_entity_names():
                    # Run KG inference
                    from app.analysis.knowledge_graph import infer_concepts
                    profile.inferred_concepts = infer_concepts(profile.get_all_entity_names())
                save_profile(db, row["id"], profile)
                extracted_count += 1
            except Exception as e:
                logger.warning("AI extraction failed for %s: %s", row["id"], e)
        if extracted_count > 0:
            logger.info("AI extracted %d new profiles", extracted_count)
        else:
            logger.info("All profiles already cached")
    except Exception as exc:
        logger.warning("AI Understanding layer init skipped: %s", exc)

    # 9. Init API modules
    health.init_health(index, llm, scorer)
    search.init_search(retriever, ranker)
    rank.init_rank(ranker)
    analyze_api.init_analyze(encoder, scorer, llm=llm if llm and llm.is_loaded else None)
    explain.init_explain(llm)

    # 9. Warmup: prime SentenceTransformer and CrossEncoder so first user
    #    request doesn't pay cold-start latency (~10s on CPU).
    logger.info("Warming up models…")
    try:
        encoder.encode(["warmup data scientist python query"])
        scorer.score_pairs([("warmup query data scientist", "warmup resume text python sql")])
        logger.info("Warmup complete")
    except Exception as exc:
        logger.warning("Model warmup failed (continuing anyway): %s", exc)

    logger.info(f"Ready. Dense index: {index.size()} resumes, BM25: {bm25.size() if bm25 else 0} docs")
    yield

    # ── Shutdown (order matters) ─────────────────────────────────
    # 1. Stop accepting new work from the batcher
    scorer.stop()

    # 2. Close database pool last — SQLite connections must outlive
    #    any queries that might still be in-flight.
    close_db()
    logger.info("Shutdown complete")


def _build_and_save_index(encoder: TextEncoder, index: FAISSIndex) -> None:
    """Load dataset, clean, encode, build FAISS index, persist."""
    resolver = DatasetResolver()
    df = resolver.load()
    cleaner = TextCleaner()
    df = cleaner.clean(df)

    # Save cleaned data
    df.to_csv(settings.cleaned_data_path, index=False)

    # Seed SQLite
    db = get_db()
    for _, row in df.iterrows():
        db.execute(
            """INSERT OR REPLACE INTO resumes
               (id, category, skills, education, experience, certifications, projects, cleaned_text)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (row["ID"], row["Category"], row["Skills"], row["Education"],
             row["Experience"], row["Certifications"], row["Projects"], row["cleaned_text"]),
        )
    # Seed JDs
    jds = generate_job_descriptions()
    for jd in jds:
        db.execute(
            "INSERT OR REPLACE INTO job_descriptions (id, category, text) VALUES (?, ?, ?)",
            (jd["id"], jd["category"], jd["text"]),
        )
    db.commit()

    # Encode and build index
    texts = df["cleaned_text"].tolist()
    ids = df["ID"].tolist()
    embeddings = encoder.encode(texts)
    index.build(embeddings, ids)
    index.save(settings.faiss_index_path, settings.resume_ids_path)

    # Save raw embeddings for eval
    import numpy as np
    np.save(settings.embeddings_path, embeddings)

    logger.info(f"Index built: {len(ids)} resumes, {len(jds)} job descriptions")


def _build_bm25_index(bm25: BM25Index) -> None:
    """Build BM25 sparse index from SQLite resumes."""
    try:
        db = get_db()
        rows = db.execute(
            "SELECT id, cleaned_text FROM resumes WHERE cleaned_text IS NOT NULL AND cleaned_text != ''"
        ).fetchall()

        if not rows:
            logger.warning("No resume data found for BM25 index")
            return

        docs = [(row["id"], row["cleaned_text"]) for row in rows]
        bm25.build(docs)
        logger.info(f"BM25 index built with {len(docs)} documents")
    except Exception as e:
        logger.warning(f"Could not build BM25 index: {e}")


app = FastAPI(
    title="Semantic Talent Match Engine",
    version="1.0.0",
    lifespan=lifespan,
)

@app.middleware("http")
async def cleanup_middleware(request, call_next):
    """Release thread-local resources after every response.

    Prevents per-request accumulation of SQLite connections and
    other thread-bound state across the worker thread pool.
    """
    try:
        response = await call_next(request)
        return response
    finally:
        release_thread_resources()


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiter: 100 requests/minute per IP (applied after CORS check)
app.add_middleware(RateLimiterMiddleware, max_requests=100, window_seconds=60)

app.include_router(health.router)
app.include_router(search.router)
app.include_router(rank.router)
app.include_router(analyze_api.router)
app.include_router(explain.router)
app.include_router(settings_api.router)
app.include_router(openai_proxy.router)
