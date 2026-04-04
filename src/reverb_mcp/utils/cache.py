from __future__ import annotations

import functools
import json
import time
from collections.abc import Callable
from typing import Any, TypeVar

F = TypeVar("F", bound=Callable[..., Any])


class TTLCache:
    """Simple dict-based cache with per-entry TTL."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[object, float]] = {}

    def get(self, key: str) -> object | None:
        """Return cached value, or None if missing or expired."""
        entry = self._store.get(key)
        if entry is None:
            return None
        value, expiry = entry
        if time.monotonic() >= expiry:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: object, *, ttl_seconds: int) -> None:
        """Store a value with a TTL in seconds."""
        self._store[key] = (value, time.monotonic() + ttl_seconds)

    def invalidate(self, key: str) -> None:
        """Remove an entry by key. No-op if missing."""
        self._store.pop(key, None)


def _make_key(
    fn_name: str,
    args: tuple[Any, ...],  # noqa: ARG001 - positional args are always the client; skip them
    kwargs: dict[str, Any],
    *,
    exclude_keys: frozenset[str] = frozenset({"per_page"}),
) -> str:
    """Build a deterministic cache key from function name and kwargs."""
    filtered = {k: v for k, v in kwargs.items() if k not in exclude_keys}
    return f"{fn_name}:{json.dumps(filtered, sort_keys=True, default=str)}"


def make_cached(cache: TTLCache, ttl_seconds: int) -> Callable[[F], F]:
    """Return a decorator that caches function results in *cache* for *ttl_seconds*.

    Supports a ``force_refresh`` kwarg (popped before forwarding to the wrapped
    function) that invalidates the cache entry before fetching a fresh result.
    """

    def decorator(fn: F) -> F:
        fn_name = getattr(fn, "__name__", repr(fn))

        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:  # noqa: ANN401 — wrapper must accept/return arbitrary types
            force = bool(kwargs.pop("force_refresh", False))
            key = _make_key(fn_name, args, kwargs)
            if force:
                cache.invalidate(key)
            hit = cache.get(key)
            if hit is not None:
                return hit
            result = fn(*args, **kwargs)
            cache.set(key, result, ttl_seconds=ttl_seconds)
            return result

        return wrapper  # type: ignore[return-value]

    return decorator
