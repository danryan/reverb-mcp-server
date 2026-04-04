from __future__ import annotations

import random
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

    import requests

HTTP_TOO_MANY_REQUESTS = 429
_MAX_BACKOFF_SECONDS = 60.0


def retry_with_backoff(
    request_fn: Callable[[], requests.Response],
    *,
    max_retries: int = 5,
) -> requests.Response:
    """Retry a request on 429 with exponential backoff and jitter.

    Only retries on HTTP 429. All other status codes return immediately.
    After max_retries exhausted, returns the last response.
    """
    response = request_fn()
    for attempt in range(max_retries):
        if response.status_code != HTTP_TOO_MANY_REQUESTS:
            return response
        backoff = min(2**attempt, _MAX_BACKOFF_SECONDS)
        jitter = random.uniform(0, backoff * 0.5)  # noqa: S311 — not for crypto
        time.sleep(backoff + jitter)
        response = request_fn()
    return response
