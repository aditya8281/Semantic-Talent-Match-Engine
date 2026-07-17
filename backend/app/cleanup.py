"""
Per-request cleanup: release thread-local resources after each response.
"""

import logging

logger = logging.getLogger(__name__)


def release_thread_resources() -> None:
    """Release thread-local resources for the current worker thread.

    Safe to call from FastAPI middleware after every response.
    Idempotent — resources that were already released are no-ops.
    """
    from app.models.database import release_current_connection

    release_current_connection()
