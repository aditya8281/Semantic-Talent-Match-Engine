import sqlite3
from pathlib import Path

from app.config import settings

_connection: sqlite3.Connection | None = None


def get_db() -> sqlite3.Connection:
    """Get or create SQLite connection. Connection is long-lived."""
    global _connection
    if _connection is None:
        db_path = Path(settings.database_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        _connection = sqlite3.connect(str(db_path), check_same_thread=False)
        _connection.row_factory = sqlite3.Row
        _init_schema(_connection)
    return _connection


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS resumes (
            id TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            skills TEXT,
            education TEXT,
            experience TEXT,
            certifications TEXT,
            projects TEXT,
            cleaned_text TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS job_descriptions (
            id TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            text TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id TEXT NOT NULL,
            model_name TEXT NOT NULL,
            precision_at_10 REAL,
            recall_at_10 REAL,
            mrr REAL,
            ndcg_at_10 REAL,
            precision_at_5 REAL,
            recall_at_5 REAL,
            evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()


def close_db() -> None:
    global _connection
    if _connection is not None:
        _connection.close()
        _connection = None
