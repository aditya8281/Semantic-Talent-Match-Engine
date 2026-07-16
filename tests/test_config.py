from app.config import Settings, settings


def test_settings_defaults():
    """Default settings use expected values."""
    assert settings.embedding_model == "all-MiniLM-L6-v2"
    assert settings.cross_encoder_model == "cross-encoder/ms-marco-MiniLM-L-6-v2"
    assert settings.use_local_llm is False
    assert settings.top_k_retrieve == 100
    assert settings.top_k_rerank == 10
    assert settings.random_seed == 42
    assert settings.host == "0.0.0.0"


def test_settings_env_file_configured():
    """Settings is configured to load from .env file."""
    assert settings.model_config.get("env_file") == ".env"


def test_settings_custom_values():
    """Settings can be instantiated with custom values."""
    custom = Settings(
        embedding_model="custom-model",
        use_local_llm=True,
        top_k_retrieve=50,
    )
    assert custom.embedding_model == "custom-model"
    assert custom.use_local_llm is True
    assert custom.top_k_retrieve == 50
    assert custom.top_k_rerank == 10  # default preserved
