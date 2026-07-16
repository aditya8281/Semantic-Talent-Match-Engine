from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Model configuration
    embedding_model: str = "all-MiniLM-L6-v2"
    cross_encoder_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    llm_model: str = "Qwen/Qwen2.5-1.5B-Instruct"

    # Feature toggles
    use_local_llm: bool = False

    # Paths
    faiss_index_path: str = "data/processed/resumes.index"
    resume_ids_path: str = "data/processed/resume_ids.pkl"
    embeddings_path: str = "data/processed/embeddings.npy"
    database_path: str = "data/processed/database.sqlite"
    cleaned_data_path: str = "data/processed/resumes_clean.csv"

    # Retrieval parameters
    top_k_retrieve: int = 100
    top_k_rerank: int = 10

    # CORS
    cors_origins: str = "*"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "info"

    # Reproducibility
    random_seed: int = 42

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
