"""Polling замість time.sleep: чекаємо умову з таймаутом і зрозумілою помилкою."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class WaitTimeoutError(AssertionError):
    pass


def wait_until(
    fn: Callable[[], T | None],
    *,
    timeout_s: float,
    interval_s: float = 0.25,
    message: str = "condition was not met",
) -> T:
    """Викликає fn, доки вона не поверне truthy-значення, і повертає його."""
    deadline = time.monotonic() + timeout_s
    last_exc: Exception | None = None
    while time.monotonic() < deadline:
        try:
            result = fn()
            if result:
                return result
        except Exception as exc:
            last_exc = exc
        time.sleep(interval_s)
    suffix = f" (last error: {last_exc!r})" if last_exc else ""
    raise WaitTimeoutError(f"Timed out after {timeout_s}s: {message}{suffix}")
