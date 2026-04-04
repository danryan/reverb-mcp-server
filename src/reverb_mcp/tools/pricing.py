from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from reverb_mcp import config
from reverb_mcp.exceptions import ReverbMCPError
from reverb_mcp.utils import slim_listing
from reverb_mcp.utils.cache import TTLCache, make_cached
from reverb_mcp.utils.errors import ToolResult, error_result, success_result
from reverb_mcp.utils.pagination import paginate_all

if TYPE_CHECKING:
    from reverb_mcp.client import ReverbClient

logger = logging.getLogger(__name__)

_DEFAULT_PER_PAGE = 50

_LISTING_FIELDS: frozenset[str] = frozenset(
    {
        "id",
        "title",
        "make",
        "model",
        "condition",
        "price",
        "inventory",
        "state",
        "created_at",
        "published_at",
        "slug",
    }
)

_cache = TTLCache()
_cached = make_cached(_cache, ttl_seconds=config.SEARCH_CACHE_TTL_MINUTES * 60)


@_cached
def search_listings(  # noqa: PLR0913
    client: ReverbClient,
    *,
    query: str | None = None,
    category_uuid: str | None = None,
    condition: str | None = None,
    price_min: str | None = None,
    price_max: str | None = None,
    make: str | None = None,
    model: str | None = None,
    year: str | None = None,
    sort: str | None = None,
    state: str | None = None,
    per_page: int | None = None,
) -> ToolResult:
    """Search Reverb listings with optional filters. Fetches all pages up to SEARCH_MAX_RESULTS."""
    if not query and not category_uuid:
        return error_result("validation_error", "Either query or category_uuid is required.")

    params: dict[str, Any] = {
        "per_page": per_page if per_page is not None else _DEFAULT_PER_PAGE,
    }
    optional: dict[str, Any] = {
        "query": query,
        "category_uuid": category_uuid,
        "condition": condition,
        "price_min": price_min,
        "price_max": price_max,
        "make": make,
        "model": model,
        "year": year,
        "sort": sort,
        "state": state,
    }
    params.update({k: v for k, v in optional.items() if v is not None})

    try:
        items = paginate_all(
            client,
            "/listings",
            params=params,
            result_key="listings",
            max_items=config.SEARCH_MAX_RESULTS,
        )
    except ReverbMCPError as exc:
        logger.exception("search_listings failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "listings": [slim_listing(listing, _LISTING_FIELDS) for listing in items],
            "total": len(items),
        }
    )


@_cached
def search_sold_listings(
    client: ReverbClient,
    *,
    query: str,
    **kwargs: Any,  # noqa: ANN401
) -> ToolResult:
    """Search sold listings. Convenience wrapper that forces state=sold."""
    return search_listings(client, query=query, state="sold", **kwargs)


@_cached
def get_price_guide(client: ReverbClient, *, query: str) -> ToolResult:
    """Fetch Reverb's price guide / comparison shopping data."""
    if not query:
        return error_result("validation_error", "Query is required.")

    try:
        response = client.get("/comparison_shopping", params={"query": query})
    except ReverbMCPError as exc:
        logger.exception("get_price_guide failed")
        return error_result("api_error", str(exc))

    return success_result(response)
