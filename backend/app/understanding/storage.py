"""SQLite persistence for candidate profiles and JD hiring intents."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from app.understanding.schemas import HiringIntent, StructuredProfile

logger = logging.getLogger(__name__)


def save_profile(db, resume_id: str, profile: StructuredProfile) -> None:
    """Store a structured profile in the database."""
    db.execute(
        """INSERT OR REPLACE INTO candidate_profiles
           (resume_id, profile_json, extracted_at, extraction_version)
           VALUES (?, ?, ?, ?)""",
        (
            resume_id,
            json.dumps(profile.to_dict()),
            datetime.now(timezone.utc).isoformat(),
            "v2",
        ),
    )
    db.commit()


def load_profile(db, resume_id: str) -> StructuredProfile | None:
    """Load a structured profile from the database."""
    row = db.execute(
        "SELECT profile_json FROM candidate_profiles WHERE resume_id = ?",
        (resume_id,),
    ).fetchone()
    if row is None:
        return None
    try:
        data = json.loads(row["profile_json"])
        return StructuredProfile.from_dict(data)
    except (json.JSONDecodeError, KeyError) as exc:
        logger.warning("Failed to parse profile for %s: %s", resume_id, exc)
        return None


def save_jd_profile(db, jd_text: str, intent: HiringIntent) -> None:
    """Store a JD hiring intent (keyed by text hash)."""
    jd_hash = _hash_text(jd_text)
    db.execute(
        """INSERT OR REPLACE INTO jd_profiles
           (jd_text_hash, profile_json, extracted_at, extraction_version)
           VALUES (?, ?, ?, ?)""",
        (
            jd_hash,
            json.dumps(intent.to_dict()),
            datetime.now(timezone.utc).isoformat(),
            "v2",
        ),
    )
    db.commit()


def load_jd_profile(db, jd_text: str) -> HiringIntent | None:
    """Load a JD hiring intent by text."""
    jd_hash = _hash_text(jd_text)
    row = db.execute(
        "SELECT profile_json FROM jd_profiles WHERE jd_text_hash = ?",
        (jd_hash,),
    ).fetchone()
    if row is None:
        return None
    try:
        data = json.loads(row["profile_json"])
        return HiringIntent.from_dict(data)
    except (json.JSONDecodeError, KeyError) as exc:
        logger.warning("Failed to parse JD profile: %s", exc)
        return None


def list_profiles(db) -> list[tuple[str, str]]:
    """List all cached profiles (resume_id, extracted_at)."""
    rows = db.execute(
        "SELECT resume_id, extracted_at FROM candidate_profiles ORDER BY extracted_at DESC"
    ).fetchall()
    return [(r["resume_id"], r["extracted_at"]) for r in rows]


def delete_profile(db, resume_id: str) -> None:
    """Remove a cached profile."""
    db.execute("DELETE FROM candidate_profiles WHERE resume_id = ?", (resume_id,))
    db.commit()


def _hash_text(text: str) -> str:
    import hashlib
    return hashlib.sha256(text.encode()).hexdigest()[:16]
