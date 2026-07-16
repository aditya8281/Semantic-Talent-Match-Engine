from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

import app.data.loader
from app.data.loader import DatasetResolver


class TestDatasetResolver:
    def test_load_sample_success(self, tmp_path: Path):
        """Load bundled sample CSV successfully."""
        resolver = DatasetResolver()

        sample_dir = tmp_path / "data" / "sample"
        sample_dir.mkdir(parents=True)
        sample_path = sample_dir / "sample_resumes.csv"

        df = pd.DataFrame({
            "ID": ["1", "2"],
            "Category": ["DATA SCIENCE", "WEB DEVELOPER"],
            "Skills": ["python", "javascript"],
            "Education": ["MS", "BS"],
            "Experience": ["5yr", "3yr"],
            "Certifications": ["", "AWS"],
            "Projects": ["rec sys", "web app"],
        })
        df.to_csv(sample_path, index=False)

        # Patch both the HuggingFace check and the data path
        with patch.object(resolver, "_try_huggingface", return_value=False):
            with patch.object(app.data.loader, "SAMPLE_DATA_PATH", sample_path):
                result = resolver.load()

        assert len(result) == 2
        assert list(result.columns) == [
            "ID", "Category", "Skills", "Education",
            "Experience", "Certifications", "Projects",
        ]

    def test_load_sample_missing_file(self):
        """Raise FileNotFoundError when sample file missing."""
        resolver = DatasetResolver()
        missing = Path("/nonexistent/sample_resumes.csv")

        with patch.object(resolver, "_try_huggingface", return_value=False):
            with patch.object(app.data.loader, "SAMPLE_DATA_PATH", missing):
                with pytest.raises(FileNotFoundError, match="Sample data not found"):
                    resolver.load()

    def test_try_huggingface_no_datasets(self):
        """Return False when datasets package not installed."""
        resolver = DatasetResolver()
        with patch("builtins.__import__", side_effect=ImportError):
            assert resolver._try_huggingface() is False

    def test_try_huggingface_installed(self):
        """Return True when datasets package is available."""
        resolver = DatasetResolver()
        try:
            import datasets  # noqa: F401
            assert resolver._try_huggingface() is True
        except ImportError:
            assert resolver._try_huggingface() is False
