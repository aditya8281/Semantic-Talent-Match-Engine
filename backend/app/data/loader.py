import pandas as pd
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

SAMPLE_DATA_PATH = Path(__file__).parent.parent.parent / "data" / "sample" / "sample_resumes.csv"


class DatasetResolver:
    """Load resume dataset using multiple strategies in order of preference."""

    REQUIRED_COLUMNS = ["ID", "Category", "Skills", "Education", "Experience", "Certifications", "Projects"]

    def load(self) -> pd.DataFrame:
        """Try HF datasets → kagglehub → bundled sample. Returns DataFrame with REQUIRED_COLUMNS."""
        if self._try_huggingface():
            try:
                return self._load_huggingface()
            except Exception as exc:
                logger.warning("HF dataset load failed (%s), falling back to sample", exc)
        else:
            logger.warning("HF datasets package not available, trying bundled sample")
        return self._load_sample()

    def _try_huggingface(self) -> bool:
        try:
            import datasets  # noqa: F401
            return True
        except ImportError:
            return False

    def _load_huggingface(self) -> pd.DataFrame:
        from datasets import load_dataset
        ds = load_dataset("sachinsenal/resume_dataset", split="train")
        df = ds.to_pandas()
        df = df.rename(columns={
            "ID": "ID",
            "Resume_str": "cleaned_text",
        })
        df["Category"] = df["Category"].str.strip()
        # Fill missing columns with empty string
        for col in self.REQUIRED_COLUMNS:
            if col not in df.columns:
                df[col] = ""
        logger.info(f"Loaded {len(df)} resumes from Hugging Face datasets")
        # Return required columns + any pre-existing cleaned_text
        cols = self.REQUIRED_COLUMNS + ["cleaned_text"]
        available = [c for c in cols if c in df.columns]
        return df[available]

    def _load_sample(self) -> pd.DataFrame:
        if not SAMPLE_DATA_PATH.exists():
            raise FileNotFoundError(
                f"Sample data not found at {SAMPLE_DATA_PATH}. "
                "Run `python scripts/generate_sample_data.py` first."
            )
        df = pd.read_csv(SAMPLE_DATA_PATH)
        logger.info(f"Loaded {len(df)} resumes from bundled sample")
        return df
