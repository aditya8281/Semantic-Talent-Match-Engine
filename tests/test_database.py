import sqlite3
from pathlib import Path

import pytest


def test_get_db_returns_connection():
    """get_db returns a sqlite3.Connection with Row factory."""
    from app.models.database import get_db, close_db
    conn = get_db()
    assert isinstance(conn, sqlite3.Connection)
    assert conn.row_factory is sqlite3.Row
    # Clean up
    close_db()


def test_schema_creates_tables():
    """Schema creates all expected tables."""
    from app.models.database import get_db, close_db
    conn = get_db()
    cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    tables = [row["name"] for row in cursor.fetchall()]
    assert "resumes" in tables
    assert "job_descriptions" in tables
    assert "evaluations" in tables
    close_db()


def test_resumes_table_columns():
    """resumes table has expected schema."""
    from app.models.database import get_db, close_db
    conn = get_db()
    cursor = conn.execute("PRAGMA table_info(resumes)")
    cols = {row["name"] for row in cursor.fetchall()}
    expected = {"id", "category", "skills", "education", "experience",
                "certifications", "projects", "cleaned_text"}
    assert cols == expected
    close_db()


def test_resume_insert_and_query():
    """Insert a resume row and read it back."""
    from app.models.database import get_db, close_db
    conn = get_db()

    conn.execute(
        "INSERT OR IGNORE INTO resumes "
        "(id, category, skills, education, experience, cleaned_text) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        ("unit_test_001", "DATA SCIENCE", "python, sql",
         "MS CS", "5 years", "python sql experience"),
    )
    conn.commit()

    row = conn.execute(
        "SELECT * FROM resumes WHERE id = ?", ("unit_test_001",)
    ).fetchone()

    assert row is not None
    assert row["category"] == "DATA SCIENCE"
    assert row["skills"] == "python, sql"
    assert row["cleaned_text"] == "python sql experience"

    # Clean up test data
    conn.execute("DELETE FROM resumes WHERE id = ?", ("unit_test_001",))
    conn.commit()
    close_db()


def test_close_db_resets_connection():
    """After close_db, get_db returns a fresh connection."""
    from app.models.database import get_db, close_db
    conn1 = get_db()
    close_db()
    conn2 = get_db()
    assert conn2 is not conn1
    assert isinstance(conn2, sqlite3.Connection)
    close_db()
