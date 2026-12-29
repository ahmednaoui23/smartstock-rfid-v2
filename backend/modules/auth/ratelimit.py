"""Limiteur d'essais de connexion (en mémoire, par couple IP + identifiant).

Suffisant pour une instance unique ; avec plusieurs workers, utiliser Redis.
"""
import threading
import time
from collections import defaultdict, deque
from typing import Callable, Deque, Dict

from fastapi import HTTPException


class LoginRateLimiter:
    def __init__(self, max_attempts: int, window_seconds: int, clock: Callable[[], float] = time.monotonic):
        self.max_attempts = max_attempts
        self.window = window_seconds
        self._clock = clock
        self._failures: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _purge(self, key: str) -> Deque[float]:
        attempts = self._failures[key]
        limit = self._clock() - self.window
        while attempts and attempts[0] < limit:
            attempts.popleft()
        return attempts

    def check(self, key: str) -> None:
        with self._lock:
            if len(self._purge(key)) >= self.max_attempts:
                raise HTTPException(
                    status_code=429,
                    detail="Trop de tentatives de connexion. Réessayez plus tard.",
                )

    def register_failure(self, key: str) -> None:
        with self._lock:
            self._purge(key).append(self._clock())

    def reset(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)
