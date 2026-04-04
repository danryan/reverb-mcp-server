from __future__ import annotations

import logging
import statistics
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


_FEE_RATE = 0.923  # 5% selling + 2.7% payment processing
_MIN_COMPS = 5
_MAX_COMPS_FOR_MEDIAN = 10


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


def find_deals(  # noqa: PLR0913
    client: ReverbClient,
    *,
    category_uuid: str | None = None,
    query: str | None = None,
    max_price: str | None = None,
    condition: str | None = None,
    min_discount_pct: int = 15,
    min_profit_usd: float = 20.0,
    min_comps: int = _MIN_COMPS,
) -> ToolResult:
    """Find underpriced listings by comparing active prices to recent sold medians.

    Scans active listings in a category or keyword search, fetches sold comps
    per unique make+model, and returns items priced significantly below market
    median, ranked by estimated profit after fees.

    Args:
        client: Reverb API client.
        category_uuid: Category UUID to scan. At least one of query or category_uuid required.
        query: Keyword search term. At least one of query or category_uuid required.
        max_price: Upper price limit in USD (e.g. "500").
        condition: Filter by condition slug (e.g. "excellent").
        min_discount_pct: Minimum % below median sold to include (default 15).
        min_profit_usd: Minimum estimated profit after fees in USD (default 20.0).
        min_comps: Minimum sold comps required to trust the median (default 5).

    Returns:
        ToolResult with deals list sorted by estimated profit descending.
    """
    if not query and not category_uuid:
        return error_result("validation_error", "Either query or category_uuid is required.")

    active_result = search_listings(
        client,
        query=query,
        category_uuid=category_uuid,
        state="live",
        sort="date",
        price_max=max_price,
        condition=condition,
        per_page=50,
    )
    if not active_result["success"]:
        return active_result

    active_listings: list[dict[str, Any]] = active_result["data"]["listings"]

    # Group by (make, model) to batch comp fetches
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for listing in active_listings:
        make = listing.get("make", "").strip()
        model = listing.get("model", "").strip()
        if not make or not model:
            continue
        key = (make, model)
        groups.setdefault(key, []).append(listing)

    deals: list[dict[str, Any]] = []
    thin_market_count = 0

    for (make, model), group in groups.items():
        comp_query = f"{make} {model}"
        comps_result = search_sold_listings(client, query=comp_query, condition=condition)
        if not comps_result["success"]:
            logger.warning("Comps fetch failed for %s: %s", comp_query, comps_result.get("error"))
            continue

        # Filter to same make to exclude accessories, stands, and clones
        same_make = [c for c in comps_result["data"]["listings"] if c.get("make", "").lower() == make.lower()]

        if len(same_make) < min_comps:
            thin_market_count += len(group)
            logger.debug("Thin market for %s (%d comps)", comp_query, len(same_make))
            continue

        comp_prices = [
            float(c["price"]["amount"]) for c in same_make[:_MAX_COMPS_FOR_MEDIAN] if c.get("price", {}).get("amount")
        ]
        if not comp_prices:
            thin_market_count += len(group)
            continue

        median_price = statistics.median(comp_prices)

        for listing in group:
            try:
                list_price = float(listing["price"]["amount"])
            except (KeyError, ValueError, TypeError):
                continue

            if list_price <= 0 or median_price <= 0:
                continue

            discount_pct = (median_price - list_price) / median_price * 100
            est_profit = median_price * _FEE_RATE - list_price

            if discount_pct >= min_discount_pct and est_profit >= min_profit_usd:
                deals.append(
                    {
                        "id": listing.get("id"),
                        "title": listing.get("title", ""),
                        "make": make,
                        "model": model,
                        "condition": listing.get("condition", {}).get("display_name", ""),
                        "list_price": list_price,
                        "median_sold": round(median_price, 2),
                        "discount_pct": round(discount_pct, 1),
                        "est_profit_usd": round(est_profit, 2),
                        "comps_count": len(same_make),
                    }
                )

    deals.sort(key=lambda d: d["est_profit_usd"], reverse=True)

    return success_result(
        {
            "deals": deals,
            "total_deals": len(deals),
            "total_scanned": len(active_listings),
            "skipped_thin_market": thin_market_count,
        }
    )
