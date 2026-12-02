"""Circuit breaker and retry helpers for remote agent calls."""

from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass


class CircuitOpenError(RuntimeError):
    """Raised when an agent circuit is open and calls are short-circuited."""


@dataclass
class _CircuitState:
    failures: int = 0
    opened_until: float = 0.0


class CircuitBreaker:
    """Simple per-target circuit breaker.

    Opens after consecutive failures and rejects calls until a cool-down
    elapses, then allows a single trial call (half-open behaviour).
    """

    def __init__(
        self,
        *,
        failure_threshold: int,
        reset_timeout_seconds: float,
    ) -> None:
        self.failure_threshold = max(1, failure_threshold)
        self.reset_timeout_seconds = max(1.0, reset_timeout_seconds)
        self._states: dict[str, _CircuitState] = {}
        self._lock = threading.Lock()

    def before_call(self, target: str) -> None:
        with self._lock:
            state = self._states.setdefault(target, _CircuitState())
            now = time.monotonic()
            if state.opened_until > now:
                remaining = state.opened_until - now
                raise CircuitOpenError(
                    f"Circuit open for {target}; "
                    f"retry after {remaining:.1f}s."
                )
            if state.opened_until and state.opened_until <= now:
                # Half-open: allow one probe; keep failure count until success.
                state.opened_until = 0.0

    def record_success(self, target: str) -> None:
        with self._lock:
            self._states[target] = _CircuitState()

    def record_failure(self, target: str) -> None:
        with self._lock:
            state = self._states.setdefault(target, _CircuitState())
            state.failures += 1
            if state.failures >= self.failure_threshold:
                state.opened_until = (
                    time.monotonic() + self.reset_timeout_seconds
                )


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return int(raw)


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return float(raw)


AGENT_CIRCUIT_FAILURE_THRESHOLD = _env_int(
    "AGENT_CIRCUIT_FAILURE_THRESHOLD",
    3,
)
AGENT_CIRCUIT_RESET_SECONDS = _env_float(
    "AGENT_CIRCUIT_RESET_SECONDS",
    30.0,
)
AGENT_RETRY_ATTEMPTS = _env_int("AGENT_RETRY_ATTEMPTS", 2)
AGENT_RETRY_BACKOFF_SECONDS = _env_float(
    "AGENT_RETRY_BACKOFF_SECONDS",
    0.5,
)

agent_circuit_breaker = CircuitBreaker(
    failure_threshold=AGENT_CIRCUIT_FAILURE_THRESHOLD,
    reset_timeout_seconds=AGENT_CIRCUIT_RESET_SECONDS,
)


def sleep_backoff(attempt: int) -> None:
    """Exponential backoff: base * 2^(attempt-1)."""
    delay = AGENT_RETRY_BACKOFF_SECONDS * (2 ** max(0, attempt - 1))
    time.sleep(delay)
