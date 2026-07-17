"""
Batched cross-encoder scorer with backpressure, timeout, and circuit breaker.

Accumulates score requests from multiple threads and processes them
in a single model predict() call, preventing VRAM OOM under concurrent load.

Safety features:
  - Backpressure: max pending queue size rejects callers when drain is slow.
  - Timeout: each score_pairs() call blocks at most `timeout_ms` before raising.
  - Circuit breaker: N consecutive predict failures open the circuit;
    subsequent callers get zero scores (fast path) instead of hitting a
    broken model every time.  Auto-half-opens after cooldown to probe.
"""

import logging
import threading
import time
from dataclasses import dataclass, field

import numpy as np

logger = logging.getLogger(__name__)

# ── Circuit breaker states ──────────────────────────────────────────
STATE_CLOSED = "closed"       # normal operation
STATE_OPEN = "open"           # failing — fast-zero
STATE_HALF_OPEN = "half_open"  # probe after cooldown


@dataclass
class _BatchItem:
    """One caller's pending score request."""
    pairs: list[tuple[str, str]]
    result: list = field(default_factory=list)  # mutable container for scores
    event: threading.Event = field(default_factory=threading.Event)


class BatchedCEScorer:
    """Thread-safe batched wrapper with backpressure, timeout, and circuit breaker.

    Usage:
        scorer = BatchedCEScorer(model, max_batch_size=64, max_wait_ms=50)
        scores = scorer.score_pairs(pairs)  # blocks until resolved
    """

    def __init__(
        self,
        model,
        max_batch_size: int = 64,
        max_wait_ms: float = 50.0,
        timeout_ms: float = 30_000.0,
        max_pending: int = 200,
        circuit_breaker_threshold: int = 3,
        circuit_breaker_cooldown_s: float = 30.0,
    ):
        """
        Args:
            model: loaded CrossEncoder instance.
            max_batch_size: Max pairs per predict() call.
            max_wait_ms: Max ms to wait collecting more items before flushing.
            timeout_ms: Max ms a caller blocks in score_pairs().
            max_pending: Max queued _BatchItems before reject (backpressure).
            circuit_breaker_threshold: Consecutive failures to open circuit.
            circuit_breaker_cooldown_s: Seconds before half-open probe.
        """
        self._model = model
        self._max_batch_size = max_batch_size
        self._max_wait_s = max_wait_ms / 1000.0
        self._timeout_s = timeout_ms / 1000.0
        self._max_pending = max_pending

        # Circuit breaker state
        self._cb_state = STATE_CLOSED
        self._cb_failures = 0
        self._cb_threshold = circuit_breaker_threshold
        self._cb_cooldown = circuit_breaker_cooldown_s
        self._cb_last_failure = 0.0
        self._cb_lock = threading.Lock()

        self._lock = threading.Lock()
        self._pending: list[_BatchItem] = []
        self._flush_event = threading.Event()

        self._thread = threading.Thread(
            target=self._drain_loop, daemon=True, name="ce-batcher"
        )
        self._stopped = False
        self._thread.start()

        logger.info(
            "BatchedCE started: max_batch_size=%d, max_wait=%.0fms, "
            "timeout=%.0fms, max_pending=%d, cb_threshold=%d, cb_cooldown=%.0fs",
            max_batch_size,
            max_wait_ms,
            timeout_ms,
            max_pending,
            circuit_breaker_threshold,
            circuit_breaker_cooldown_s,
        )

    # ── Public API ──────────────────────────────────────────────────

    @property
    def circuit_state(self) -> str:
        """Current circuit breaker state string."""
        with self._cb_lock:
            # Auto-recover after cooldown
            if self._cb_state == STATE_OPEN:
                if time.monotonic() - self._cb_last_failure >= self._cb_cooldown:
                    self._cb_state = STATE_HALF_OPEN
                    logger.info("CE circuit half-open — probe ready")
            return self._cb_state

    @property
    def circuit_failures(self) -> int:
        """Consecutive failure count (resets on success)."""
        with self._cb_lock:
            return self._cb_failures

    def score_pairs(self, pairs: list[tuple[str, str]]) -> list[float]:
        """Submit pairs for scoring. Blocks until resolved.

        Args:
            pairs: List of (query, doc) text pairs.

        Returns:
            List of sigmoid-scaled scores in [0, 1], one per pair.

        Raises:
            RuntimeError: If stopped, pending queue is full (backpressure),
                         or request times out.
        """
        if self._stopped:
            raise RuntimeError("Batched scorer is stopped")

        # Fast path: circuit is open → return zeros immediately
        if self.circuit_state == STATE_OPEN:
            logger.debug("CE circuit open — returning zero scores (fast path)")
            return [0.0] * len(pairs)

        # Backpressure check before allocating
        with self._lock:
            if len(self._pending) >= self._max_pending:
                raise RuntimeError(
                    f"CE batcher queue full ({len(self._pending)} >= {self._max_pending}). "
                    "Try again later."
                )
            item = _BatchItem(pairs)
            self._pending.append(item)
            self._flush_event.set()

        # Block with timeout
        if not item.event.wait(timeout=self._timeout_s):
            # Timed out — remove from pending if still there
            with self._lock:
                if item in self._pending:
                    self._pending.remove(item)
            raise RuntimeError(
                f"CE batcher request timed out after {self._timeout_s:.1f}s"
            )

        return item.result[0]

    def stop(self) -> None:
        """Signal drain thread to stop (e.g. during app shutdown)."""
        self._stopped = True
        self._flush_event.set()
        logger.info("BatchedCE scorer stopped")

    # ── Circuit breaker helpers ─────────────────────────────────────

    def _record_success(self) -> None:
        with self._cb_lock:
            self._cb_failures = 0
            if self._cb_state == STATE_HALF_OPEN:
                self._cb_state = STATE_CLOSED
                logger.info("CE circuit closed — model recovered")

    def _record_failure(self) -> None:
        with self._cb_lock:
            self._cb_failures += 1
            self._cb_last_failure = time.monotonic()
            if self._cb_failures >= self._cb_threshold:
                self._cb_state = STATE_OPEN
                logger.warning(
                    "CE circuit OPEN after %d consecutive failures — "
                    "fast-zero for %.0fs",
                    self._cb_failures,
                    self._cb_cooldown,
                )

    # ── Drain loop ──────────────────────────────────────────────────

    def _drain_loop(self) -> None:
        """Background: drain queue, batch into predict calls, resolve callers."""
        while not self._stopped:
            batch = self._wait_for_batch()
            if not batch:
                continue

            # Merge pairs from all waiting callers into one predict call
            all_pairs: list[tuple[str, str]] = []
            splits: list[tuple[int, _BatchItem]] = []
            for item in batch:
                all_pairs.extend(item.pairs)
                splits.append((len(item.pairs), item))

            if not all_pairs:
                continue

            try:
                logits = self._model.predict(
                    all_pairs,
                    batch_size=min(len(all_pairs), self._max_batch_size),
                    show_progress_bar=False,
                )
                scores = (
                    1.0 / (1.0 + np.exp(-np.clip(logits, -50, 50)))
                ).tolist()

                idx = 0
                for n, item in splits:
                    item.result.append(scores[idx: idx + n])
                    idx += n
                    item.event.set()

                self._record_success()
            except Exception:
                logger.exception("CE predict batch failed (%d pairs)", len(all_pairs))
                self._record_failure()
                # Fall back to zeros so callers don't hang forever
                for item in batch:
                    item.result.append([0.0] * len(item.pairs))
                    item.event.set()

    def _wait_for_batch(self) -> list[_BatchItem]:
        """Block until items arrive, then optionally collect more up to the limit."""
        self._flush_event.wait()
        self._flush_event.clear()

        with self._lock:
            batch = list(self._pending)
            self._pending.clear()

        if not batch:
            return []

        if len(batch) >= self._max_batch_size:
            return batch

        deadline = time.monotonic() + self._max_wait_s
        while len(batch) < self._max_batch_size:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            self._flush_event.wait(timeout=remaining)
            self._flush_event.clear()
            with self._lock:
                slots = self._max_batch_size - len(batch)
                n = min(slots, len(self._pending))
                batch.extend(self._pending[:n])
                self._pending = self._pending[n:]
                if self._pending:
                    self._flush_event.set()

        return batch
