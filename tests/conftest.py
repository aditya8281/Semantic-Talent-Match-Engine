import pytest
import pandas as pd
import numpy as np

# Override database path to use :memory: for all tests
from app.config import settings
settings.database_path = ":memory:"

SAMPLE_DF = pd.DataFrame({
    "ID": ["test_001", "test_002"],
    "Category": ["DATA SCIENCE", "WEB DEVELOPER"],
    "Skills": ["Python, Machine Learning, SQL", "JavaScript, React, CSS"],
    "Education": ["MS in CS", "BS in CS"],
    "Experience": ["5 years building ML models", "3 years building web apps"],
    "Certifications": ["AWS Certified", ""],
    "Projects": ["Built recommendation system", "Built e-commerce site"],
})


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return SAMPLE_DF.copy()


@pytest.fixture
def sample_embeddings() -> np.ndarray:
    rng = np.random.RandomState(42)
    embs = rng.randn(10, 384).astype(np.float32)
    # Normalize
    norms = np.linalg.norm(embs, axis=1, keepdims=True)
    return embs / norms
