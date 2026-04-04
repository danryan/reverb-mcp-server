from __future__ import annotations

from typing import Any


def slim_listing(listing: dict[str, Any], fields: frozenset[str]) -> dict[str, Any]:
    """Return a listing dict containing only the specified fields."""
    return {k: v for k, v in listing.items() if k in fields}
