"""
Connection-pooled SQLite access for thread-safe concurrent reads.

Uses a simple queue-based pool: N connections are created on demand
and reused across threads.  Each get_db() call returns a connection
from the pool; the caller holds it until the response finishes,
then returns it via _release_db().

Designed for FastAPI's thread-per-request model: each request thread
acquires a connection, uses it, and releases it back.
"""

import queue
import sqlite3
import threading
from pathlib import Path

from app.config import settings

_logger = None


def _get_logger():
    global _logger
    if _logger is None:
        import logging
        _logger = logging.getLogger(__name__)
    return _logger


# Pool state
_pool: queue.Queue[sqlite3.Connection] | None = None
_pool_lock = threading.Lock()
_pool_size = 0
_MAX_POOL = 20  # max concurrent connections (overridden by settings)

# Thread-local tracking for nested calls
_local = threading.local()


def get_db() -> sqlite3.Connection:
    """Acquire a SQLite connection from the pool (or create one).

    Blocks if all connections are in use.  The caller MUST release
    it via _release_db() — preferably through _db_context().
    """
    global _pool, _pool_size

    # Fast path: reuse existing thread-local connection
    conn = getattr(_local, "connection", None)
    if conn is not None:
        return conn

    with _pool_lock:
        if _pool is None:
            _pool = queue.Queue(maxsize=_MAX_POOL)
            _pool_size = 0  # will grow on demand
            _get_logger().info("Connection pool created (max=%d)", _MAX_POOL)

    try:
        conn = _pool.get(block=False)
    except queue.Empty:
        # Pool exhausted — try to expand up to _MAX_POOL
        with _pool_lock:
            if _pool_size < _MAX_POOL:
                _pool_size += 1
                _get_logger().info("Expanding DB pool to %d/%d", _pool_size, _MAX_POOL)
                conn = _create_connection()
                # New connection goes directly to caller (not in pool yet)
                _local.connection = conn
                return conn
            else:
                _get_logger().warning("DB pool at max (%d) — waiting for release", _MAX_POOL)
                # Block for up to 30s, then create temp
                try:
                    conn = _pool.get(block=True, timeout=30.0)
                    _local.connection = conn
                    return conn
                except queue.Empty:
                    _get_logger().warning("DB pool exhausted — creating temp connection")
                    conn = _create_connection()
                    _local._is_temp = True
                    _local.connection = conn
                    return conn

    # Verify connection is healthy before handing it out
    try:
        conn.execute("SELECT 1").fetchall()
    except sqlite3.Error:
        _get_logger().warning("Recreating stale SQLite connection")
        conn.close()
        conn = _create_connection()

    _local.connection = conn
    return conn


def _release_db(conn: sqlite3.Connection) -> None:
    """Return a connection to the pool (or close it if it was temporary)."""
    if getattr(_local, "_is_temp", False):
        try:
            conn.close()
        except Exception:
            pass
        _local._is_temp = False
        _local.connection = None
        return

    _local.connection = None
    if _pool is not None:
        try:
            _pool.put_nowait(conn)
        except queue.Full:
            _get_logger().warning("Pool full, closing connection")
            conn.close()


def _create_connection() -> sqlite3.Connection:
    """Create a new SQLite connection with schema initialized."""
    db_path = Path(settings.database_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA cache_size=-8000")  # ~8 MB cache
    # Foreign keys off unless we define relations
    conn.execute("PRAGMA foreign_keys=OFF")
    _init_schema(conn)
    return conn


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

        CREATE TABLE IF NOT EXISTS enriched_resumes (
            resume_id TEXT PRIMARY KEY,
            skills_json TEXT NOT NULL DEFAULT '[]',
            concepts_json TEXT NOT NULL DEFAULT '[]',
            domains_json TEXT NOT NULL DEFAULT '[]',
            enriched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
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

        CREATE TABLE IF NOT EXISTS candidate_profiles (
            resume_id TEXT PRIMARY KEY,
            profile_json TEXT NOT NULL,
            extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            extraction_version TEXT NOT NULL DEFAULT 'v2'
        );

        CREATE TABLE IF NOT EXISTS jd_profiles (
            jd_text_hash TEXT PRIMARY KEY,
            profile_json TEXT NOT NULL,
            extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            extraction_version TEXT NOT NULL DEFAULT 'v2'
        );
    """)
    conn.commit()


def close_db() -> None:
    """Close all pooled connections.  Called during app shutdown."""
    global _pool, _pool_size
    conn = getattr(_local, "connection", None)
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
        _local.connection = None

    if _pool is not None:
        while True:
            try:
                conn = _pool.get_nowait()
                conn.close()
            except queue.Empty:
                break
    _pool = None
    _pool_size = 0
    _get_logger().info("All database connections closed")


def release_current_connection() -> None:
    """Release the current thread's connection back to the pool."""
    conn = getattr(_local, "connection", None)
    if conn is not None:
        _release_db(conn)


# Patch all current callers: the retriever and main already call get_db()
# but never release.  For backward compat, we keep the old single-connection
# behavior as the default, but expose pooled access.
#
# Callers can either:
#   - Use DBContext() context manager
#   - Call release_current_connection() manually
#   - Nothing changes (connection stays thread-local until next call)
#
# Since SQLite in WAL mode supports concurrent reads, the pool is
# transparent for read-heavy workloads.
