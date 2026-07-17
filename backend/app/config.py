from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── Model configuration ──────────────────────────────────────
    embedding_model: str = "all-MiniLM-L6-v2"
    cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    llm_model: str = "Qwen/Qwen2.5-1.5B-Instruct"
    use_local_llm: bool = True  # downloads ~3GB model on first /explain

    # ── Paths ────────────────────────────────────────────────────
    faiss_index_path: str = "data/processed/resumes.index"
    resume_ids_path: str = "data/processed/resume_ids.pkl"
    embeddings_path: str = "data/processed/embeddings.npy"
    database_path: str = "data/processed/database.sqlite"
    cleaned_data_path: str = "data/processed/resumes_clean.csv"

    # ── Retrieval ────────────────────────────────────────────────
    top_k_retrieve: int = 100
    top_k_rerank: int = 10

    # ── FAISS index type ─────────────────────────────────────────
    # Options: "FlatIP" (brute-force), "IVFFlat" (inverted-file), "HNSW" (graph)
    faiss_index_type: str = "HNSW"
    # IVF: number of centroids (clusters).  sqrt(N) is a good starting point.
    faiss_ivf_nlist: int = 100
    # IVF: number of clusters to search per query.  Higher = more accurate.
    faiss_ivf_nprobe: int = 10
    # HNSW: edges per node.  16–64.  Higher = more accurate, more memory.
    faiss_hnsw_m: int = 32
    # Memory-map the index instead of loading entirely in RAM.
    faiss_use_mmap: bool = False

    # ── BM25 ─────────────────────────────────────────────────────
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    bm25_delta: float = 0.5
    bm25_use_inverted_index: bool = True  # always True in current impl

    # ── Cross-encoder ────────────────────────────────────────────
    ce_batch_size: int = 32
    ce_timeout_ms: float = 15_000.0  # caller timeout per score_pairs()

    # ── Database ─────────────────────────────────────────────────
    db_pool_max: int = 20  # max SQLite connections in pool

    # ── CORS / Server ────────────────────────────────────────────
    cors_origins: str = "*"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "info"

    # ── Reproducibility ──────────────────────────────────────────
    random_seed: int = 42

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
