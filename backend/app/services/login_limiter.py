"""Limite les essais de mot de passe par email.

Compteur en mémoire : suffisant pour l'unique instance du plan gratuit de Render.
Avec plusieurs instances, il faudrait un stockage partagé (Redis ou PostgreSQL).
"""

import threading
import time
from collections.abc import Callable

from app.core.errors import TooManyRequestsError


class LoginLimiter:
    def __init__(
        self,
        max_failures: int = 10,
        window_seconds: int = 300,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_failures = max_failures
        self._window = window_seconds
        self._clock = clock
        self._failures: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def check(self, email: str) -> None:
        with self._lock:
            self._purge()
            if len(self._failures.get(email, [])) >= self._max_failures:
                raise TooManyRequestsError(
                    "Trop de tentatives de connexion. Réessayez dans quelques minutes."
                )

    def record_failure(self, email: str) -> None:
        with self._lock:
            self._failures.setdefault(email, []).append(self._clock())

    def reset(self, email: str) -> None:
        with self._lock:
            self._failures.pop(email, None)

    def _purge(self) -> None:
        limit = self._clock() - self._window
        recent = {
            email: [moment for moment in moments if moment > limit]
            for email, moments in self._failures.items()
        }
        self._failures = {email: moments for email, moments in recent.items() if moments}


login_limiter = LoginLimiter()
