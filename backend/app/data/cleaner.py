import re
import pandas as pd


class TextCleaner:
    """Cleans and combines resume fields into a single searchable document."""

    def clean(self, df: pd.DataFrame) -> pd.DataFrame:
        """Combine fields, lowercase, strip special chars, normalize whitespace."""
        df = df.copy()
        field_names = ["Skills", "Education", "Experience", "Certifications", "Projects"]
        # Fill NaN
        for col in field_names:
            df[col] = df[col].fillna("")
        # Combine fields
        df["cleaned_text"] = df.apply(
            lambda row: " ".join(str(row[col]) for col in field_names if str(row[col]).strip()),
            axis=1,
        )
        # Normalize
        df["cleaned_text"] = df["cleaned_text"].apply(self._normalize)
        # Also normalize individual fields for display
        for col in field_names:
            df[col] = df[col].apply(lambda x: self._normalize(str(x)))
        return df

    @staticmethod
    def _normalize(text: str) -> str:
        text = text.lower()
        text = re.sub(r"[^a-z0-9\s\+#\.\-_,;:()]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text
