"""
Candidate Knowledge Memory — persists candidate profiles across sessions.

Each candidate gets a profile that accumulates over time:
  - All analyses performed
  - Skill maturity progression
  - Previously matched JDs
  - Improvement suggestions from past analyses

When analyzing a resume that matches a known candidate, previous context
is loaded to enrich the current analysis.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import time
import hashlib
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

DB_PATH = Path("data/candidate_memory.db")


class ProfileStore:
    """Persistent candidate knowledge store.

    Stores candidate profiles by hashed resume fingerprint. Supports
    incremental updates across multiple analyses.
    """

    def __init__(self, db_path: str | Path | None = None):
        self.db_path = Path(db_path or DB_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: sqlite3.Connection | None = None

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(str(self.db_path))
            self._conn.row_factory = sqlite3.Row
            self._init_db()
        return self._conn

    def _init_db(self) -> None:
        conn = self._get_conn()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS candidates (
                fingerprint TEXT PRIMARY KEY,
                name TEXT,
                email TEXT,
                created_at REAL NOT NULL DEFAULT (unixepoch()),
                updated_at REAL NOT NULL DEFAULT (unixepoch()),
                profile_json TEXT
            );
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fingerprint TEXT NOT NULL REFERENCES candidates(fingerprint),
                timestamp REAL NOT NULL DEFAULT (unixepoch()),
                job_description TEXT,
                score REAL,
                result_json TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_analyses_fp ON analyses(fingerprint);
        """)
        conn.commit()

    @staticmethod
    def _fingerprint(resume_text: str) -> str:
        """Create a deterministic fingerprint from resume text."""
        # Normalize whitespace and lowercase for stable fingerprint
        normalized = " ".join(resume_text.lower().split())
        return hashlib.sha256(normalized.encode()).hexdigest()[:16]

    def get_or_create_candidate(self, resume_text: str, name: str | None = None) -> dict:
        """Get existing candidate profile or create a new one."""
        fp = self._fingerprint(resume_text)
        conn = self._get_conn()
        row = conn.execute(
            "SELECT * FROM candidates WHERE fingerprint = ?", (fp,)
        ).fetchone()

        if row:
            profile = json.loads(row["profile_json"]) if row["profile_json"] else {}
            logger.info("Found existing candidate profile: %s", fp)
        else:
            profile = {
                "fingerprint": fp,
                "name": name or "Unknown",
                "first_seen": time.time(),
                "total_analyses": 0,
                "skill_history": {},
                "past_scores": [],
                "past_jds": [],
            }
            conn.execute(
                "INSERT INTO candidates (fingerprint, name, profile_json) VALUES (?, ?, ?)",
                (fp, profile["name"], json.dumps(profile)),
            )
            conn.commit()
            logger.info("Created new candidate profile: %s", fp)

        return {
            "fingerprint": fp,
            "profile": profile,
            "is_new": row is None,
        }

    def record_analysis(
        self,
        fingerprint: str,
        job_description: str,
        score: float,
        result: dict,
    ) -> None:
        """Record an analysis result in the candidate's history."""
        conn = self._get_conn()

        # Insert analysis record
        conn.execute(
            "INSERT INTO analyses (fingerprint, job_description, score, result_json) VALUES (?, ?, ?, ?)",
            (fingerprint, job_description[:500], score, json.dumps(result)),
        )

        # Update candidate profile
        row = conn.execute(
            "SELECT profile_json FROM candidates WHERE fingerprint = ?", (fingerprint,)
        ).fetchone()
        if not row:
            return

        profile = json.loads(row["profile_json"])
        profile["total_analyses"] = profile.get("total_analyses", 0) + 1
        profile["past_scores"] = profile.get("past_scores", []) + [score]
        profile["past_jds"] = (profile.get("past_jds", []) + [job_description[:200]])[-10:]

        # Merge skill maturity
        skill_maturity = result.get("skill_maturity", {})
        if skill_maturity:
            skill_hist = profile.get("skill_history", {})
            for skill, info in skill_maturity.items():
                if skill not in skill_hist:
                    skill_hist[skill] = []
                skill_hist[skill].append({
                    "level": info.get("level"),
                    "confidence": info.get("confidence"),
                    "timestamp": time.time(),
                })
            profile["skill_history"] = skill_hist

        conn.execute(
            "UPDATE candidates SET profile_json = ?, updated_at = ? WHERE fingerprint = ?",
            (json.dumps(profile), time.time(), fingerprint),
        )
        conn.commit()

    def get_candidate_history(self, fingerprint: str) -> dict:
        """Get full analysis history for a candidate."""
        conn = self._get_conn()

        profile_row = conn.execute(
            "SELECT * FROM candidates WHERE fingerprint = ?", (fingerprint,)
        ).fetchone()
        if not profile_row:
            return {"found": False, "fingerprint": fingerprint}

        analyses = conn.execute(
            "SELECT * FROM analyses WHERE fingerprint = ? ORDER BY timestamp DESC LIMIT 20",
            (fingerprint,),
        ).fetchall()

        return {
            "found": True,
            "fingerprint": fingerprint,
            "profile": json.loads(profile_row["profile_json"]) if profile_row["profile_json"] else {},
            "analyses": [
                {
                    "id": a["id"],
                    "timestamp": a["timestamp"],
                    "score": a["score"],
                    "jd_preview": (a["job_description"] or "")[:100],
                }
                for a in analyses
            ],
        }

    def enrich_with_memory(self, analysis_result: dict, resume_text: str) -> dict:
        """Add memory context to an analysis result."""
        candidate = self.get_or_create_candidate(resume_text)
        fp = candidate["fingerprint"]
        profile = candidate["profile"]

        if candidate["is_new"]:
            return analysis_result

        # Add memory context to the result
        past_scores = profile.get("past_scores", [])
        if past_scores:
            analysis_result["_memory"] = {
                "total_analyses": profile.get("total_analyses", 0),
                "score_trend": round(sum(past_scores) / len(past_scores), 3),
                "previous_best": max(past_scores) if past_scores else None,
                "previous_count": len(past_scores),
            }

        # Record this analysis
        self.record_analysis(
            fp,
            analysis_result.get("_jd_text", ""),
            analysis_result.get("score", 0),
            analysis_result,
        )

        return analysis_result

    def close(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None
