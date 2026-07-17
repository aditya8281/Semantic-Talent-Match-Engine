import logging

from app.embedding.encoder import TextEncoder
from app.embedding.index import FAISSIndex
from app.models.database import get_db

logger = logging.getLogger(__name__)


class ResumeRetriever:
    """Retrieve top-K resume candidates from FAISS index given a job description."""

    def __init__(self, encoder: TextEncoder, index: FAISSIndex):
        self.encoder = encoder
        self.index = index

    def retrieve(self, job_description: str, top_k: int = 100) -> list[dict]:
        """Encode JD, search FAISS, enrich with metadata from SQLite. Returns list of dicts."""
        query_vec = self.encoder.encode_query(job_description)
        results = self.index.search(query_vec, top_k)
        enriched = self._enrich(results)
        return enriched

    def _enrich(self, results: list[tuple[str, float]]) -> list[dict]:
        if not results:
            return []
        db = get_db()
        ids = [r[0] for r in results]
        placeholders = ",".join("?" for _ in ids)
        rows = db.execute(
            f"SELECT id, category, skills, education, experience, certifications, projects, cleaned_text FROM resumes WHERE id IN ({placeholders})",
            ids,  # parameterized — ? placeholders match this list
        ).fetchall()
        row_map = {row["id"]: row for row in rows}
        enriched = []
        for rid, score in results:
            row = row_map.get(rid)
            if row is None:
                continue
            enriched.append({
                "resume_id": rid,
                "category": row["category"],
                "score": score,
                "skills": row["skills"] or "",
                "education": row["education"] or "",
                "experience": row["experience"] or "",
                "cleaned_text": row["cleaned_text"] or "",
            })
        return enriched
