import pandas as pd
from app.data.cleaner import TextCleaner


def test_cleaner_adds_cleaned_text_column(sample_df: pd.DataFrame):
    cleaner = TextCleaner()
    result = cleaner.clean(sample_df)
    assert "cleaned_text" in result.columns


def test_cleaner_combines_fields(sample_df: pd.DataFrame):
    cleaner = TextCleaner()
    result = cleaner.clean(sample_df)
    text = result.loc[0, "cleaned_text"]
    assert "python" in text
    assert "machine learning" in text
    assert "sql" in text


def test_cleaner_handles_missing_values():
    df = pd.DataFrame({
        "ID": ["test_001"],
        "Category": ["DATA SCIENCE"],
        "Skills": ["Python"],
        "Education": [None],
        "Experience": [""],
        "Certifications": [None],
        "Projects": ["Built a thing"],
    })
    cleaner = TextCleaner()
    result = cleaner.clean(df)
    assert result.loc[0, "cleaned_text"] == "python built a thing"


def test_cleaner_normalizes_whitespace(sample_df: pd.DataFrame):
    sample_df.loc[0, "Skills"] = "Python,   Machine   Learning,   SQL"
    cleaner = TextCleaner()
    result = cleaner.clean(sample_df)
    assert "  " not in result.loc[0, "cleaned_text"]


def test_cleaner_lowercases(sample_df: pd.DataFrame):
    cleaner = TextCleaner()
    result = cleaner.clean(sample_df)
    assert result.loc[0, "cleaned_text"] == result.loc[0, "cleaned_text"].lower()
