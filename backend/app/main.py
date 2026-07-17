import logging
from contextlib import asynccontextmanager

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
from app.reranking.cross_encoder import CrossEncoderScorer
from app.reranking.ranker import ResumeRanker
from app.explanation.local_llm import LocalLLMExplainer
from app.api import health, search, rank, explain, analyze as analyze_api

logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
logger = logging.getLogger(__name__)

# Global state
encoder: TextEncoder | None = None
index: FAISSIndex | None = None
retriever: ResumeRetriever | None = None
ranker: ResumeRanker | None = None
llm: LocalLLMExplainer | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: load models, build index, seed DB. Shutdown: close connections."""
    global encoder, index, retriever, ranker, llm
    logger.info("Starting Semantic Talent Match Engine...")

    # 1. Load embedding model
    encoder = TextEncoder(settings.embedding_model)
    encoder.load()

    # 2. Load or build FAISS index
    index = FAISSIndex()
    if not index.load(settings.faiss_index_path, settings.resume_ids_path):
        logger.info("Building FAISS index from dataset...")
        _build_and_save_index(encoder, index)

    # 3. Load cross-encoder
    scorer = CrossEncoderScorer(settings.cross_encoder_model)
    scorer.load()

    # 4. Wire up retriever + ranker
    retriever = ResumeRetriever(encoder, index)
    ranker = ResumeRanker(scorer)

    # 5. Optional: lazy-load LLM
    if settings.use_local_llm:
        llm = LocalLLMExplainer(settings.llm_model)
        # Note: LLM loaded on first /explain call, not at startup

    # 6. Init API modules
    health.init_health(index, llm)
    search.init_search(retriever, ranker)
    rank.init_rank(ranker)
    analyze_api.init_analyze(encoder, scorer)
    explain.init_explain(llm)

    logger.info(f"Ready. Index size: {index.size()} resumes")
    yield

    # Shutdown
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


app = FastAPI(
    title="Semantic Talent Match Engine",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(search.router)
app.include_router(rank.router)
app.include_router(analyze_api.router)
app.include_router(explain.router)
