#!/usr/bin/env python3
"""Build the FAISS index from the bundled sample data. Run once during Docker build."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

import logging
logging.basicConfig(level=logging.INFO)

from app.config import settings
from app.data.loader import DatasetResolver
from app.data.cleaner import TextCleaner
from app.data.dataset import generate_job_descriptions
from app.embedding.encoder import TextEncoder
from app.embedding.index import FAISSIndex
from app.models.database import get_db


def main():
    print("Building FAISS index from sample data...")

    # Load and clean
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
    jds = generate_job_descriptions()
    for jd in jds:
        db.execute(
            "INSERT OR REPLACE INTO job_descriptions (id, category, text) VALUES (?, ?, ?)",
            (jd["id"], jd["category"], jd["text"]),
        )
    db.commit()
    print(f"SQLite seeded: {len(df)} resumes, {len(jds)} job descriptions")

    # Encode and build FAISS
    encoder = TextEncoder(settings.embedding_model)
    encoder.load()
    texts = df["cleaned_text"].tolist()
    ids = df["ID"].tolist()
    embeddings = encoder.encode(texts)

    index = FAISSIndex()
    index.build(embeddings, ids)
    index.save(settings.faiss_index_path, settings.resume_ids_path)

    import numpy as np
    np.save(settings.embeddings_path, embeddings)

    print(f"FAISS index built: {index.size()} vectors")
    print("Done.")


if __name__ == "__main__":
    main()
