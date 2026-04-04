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


_FEE_RATE = 0.923  # 5% selling + 2.7% payment processing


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


def _cheapest_in_group(
    group: list[dict[str, Any]],
    make: str,
    model: str,
) -> dict[str, Any] | None:
    """Return the cheapest listing in group as a no-comps deal entry, or None."""
    best: dict[str, Any] | None = None
    best_price = float("inf")
    for listing in group:
        try:
            price = float(listing["price"]["amount"])
        except (KeyError, ValueError, TypeError):
            continue
        if price > 0 and price < best_price:
            best_price = price
            best = listing
    if best is None:
        return None
    return {
        "id": best.get("id"),
        "title": best.get("title", ""),
        "make": make,
        "model": model,
        "condition": best.get("condition", {}).get("display_name", ""),
        "list_price": best_price,
        "market_price": None,
        "discount_pct": None,
        "est_profit_usd": None,
        "no_comps": True,
    }


def find_deals(  # noqa: PLR0912 PLR0913 -- composite tool with multiple grouping, fallback, and filtering branches
    client: ReverbClient,
    *,
    category_uuid: str | None = None,
    query: str | None = None,
    max_price: str | None = None,
    condition: str | None = None,
    min_discount_pct: int = 15,
    min_profit_usd: float = 20.0,
) -> ToolResult:
    """Find underpriced listings by comparing active prices to Reverb's price guide.

    Scans active listings in a category or keyword search, fetches the Reverb price
    guide (backed by real sold-price data) per unique make+model, and returns items
    priced below the market median, ranked by estimated profit after fees.

    Args:
        client: Reverb API client.
        category_uuid: Category UUID to scan. At least one of query or category_uuid required.
        query: Keyword search term. At least one of query or category_uuid required.
        max_price: Upper price limit in USD (e.g. "500").
        condition: Filter active listings by condition slug (e.g. "excellent").
        min_discount_pct: Minimum % below market price to include (default 15).
        min_profit_usd: Minimum estimated profit after fees in USD (default 20.0).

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

    # Group by (make, model) to batch price guide fetches
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for listing in active_listings:
        make = listing.get("make", "").strip()
        model = listing.get("model", "").strip()
        if not make or not model:
            continue
        groups.setdefault((make, model), []).append(listing)

    comped_deals: list[dict[str, Any]] = []
    no_comps_deals: list[dict[str, Any]] = []
    thin_market_count = 0

    for (make, model), group in groups.items():
        guide_result = get_price_guide(client, query=f"{make} {model}")
        if not guide_result["success"]:
            logger.warning("Price guide failed for %s %s: %s", make, model, guide_result.get("error"))
            continue

        estimated = guide_result["data"].get("estimated_value") or {}
        price_med_raw = estimated.get("price_med", {}).get("amount") if estimated else None
        if not price_med_raw:
            thin_market_count += len(group)
            logger.debug("No price guide data for %s %s — falling back to cheapest listing", make, model)
            entry = _cheapest_in_group(group, make, model)
            if entry is not None:
                no_comps_deals.append(entry)
            continue

        market_price = float(price_med_raw)
        if market_price <= 0:
            thin_market_count += len(group)
            entry = _cheapest_in_group(group, make, model)
            if entry is not None:
                no_comps_deals.append(entry)
            continue

        competition_count = len(group)

        for listing in group:
            try:
                list_price = float(listing["price"]["amount"])
            except (KeyError, ValueError, TypeError):
                continue

            if list_price <= 0:
                continue

            discount_pct = (market_price - list_price) / market_price * 100
            est_profit = market_price * _FEE_RATE - list_price

            if discount_pct >= min_discount_pct and est_profit >= min_profit_usd:
                comped_deals.append(
                    {
                        "id": listing.get("id"),
                        "title": listing.get("title", ""),
                        "make": make,
                        "model": model,
                        "condition": listing.get("condition", {}).get("display_name", ""),
                        "list_price": list_price,
                        "market_price": round(market_price, 2),
                        "discount_pct": round(discount_pct, 1),
                        "est_profit_usd": round(est_profit, 2),
                        "competition_count": competition_count,
                        "no_comps": False,
                    }
                )

    comped_deals.sort(key=lambda d: d["est_profit_usd"], reverse=True)
    no_comps_deals.sort(key=lambda d: d["list_price"])
    deals = comped_deals + no_comps_deals

    return success_result(
        {
            "deals": deals,
            "total_deals": len(comped_deals),
            "total_scanned": len(active_listings),
            "thin_market_fallbacks": thin_market_count,
        }
    )
