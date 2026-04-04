from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from reverb_mcp.exceptions import ReverbMCPError
from reverb_mcp.utils.cache import TTLCache
from reverb_mcp.utils.errors import ToolResult, error_result, success_result

if TYPE_CHECKING:
    from reverb_mcp.client import ReverbClient

logger = logging.getLogger(__name__)

_CACHE_TTL_SECONDS = 24 * 60 * 60  # 24 hours

# Module-level cache shared by all reference tools
_cache = TTLCache()


def get_categories(client: ReverbClient) -> ToolResult:
    """Fetch all Reverb listing categories (cached 24h)."""
    return _cached_fetch(client, key="categories", path="/categories/flat", result_key="categories")


def get_listing_conditions(client: ReverbClient) -> ToolResult:
    """Fetch all Reverb listing conditions (cached 24h)."""
    return _cached_fetch(client, key="conditions", path="/listing_conditions", result_key="conditions")


def get_shipping_regions(client: ReverbClient) -> ToolResult:
    """Fetch all Reverb shipping regions (cached 24h)."""
    return _cached_fetch(client, key="shipping_regions", path="/shipping/regions", result_key="shipping_regions")


def get_currencies(client: ReverbClient) -> ToolResult:
    """Fetch all Reverb listing currencies (cached 24h)."""
    return _cached_fetch(client, key="currencies", path="/currencies/listing", result_key="currencies")


def _cached_fetch(
    client: ReverbClient,
    *,
    key: str,
    path: str,
    result_key: str,
) -> ToolResult:
    """Fetch from cache or API, caching successful responses."""
    cached = _cache.get(key)
    if cached is not None:
        return success_result({result_key: cached})

    try:
        response = client.get(path)
    except ReverbMCPError as exc:
        logger.exception("Failed to fetch %s", key)
        return error_result("api_error", str(exc))

    data: Any = response.get(result_key, [])
    _cache.set(key, data, ttl_seconds=_CACHE_TTL_SECONDS)
    return success_result({result_key: data})
