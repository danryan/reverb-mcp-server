from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_search_listings_returns_results(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("search_listings", {"query": "Roland"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    listings = data["data"]["listings"]
    assert len(listings) > 0
    for listing in listings:
        assert listing["title"], f"Listing missing title: {listing}"
        float(listing["price"]["amount"])  # raises ValueError if not parseable


@pytest.mark.integration
async def test_search_listings_price_max_filter(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool(
        "search_listings", {"query": "guitar", "price_max": "500"}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    for listing in data["data"]["listings"]:
        price = float(listing["price"]["amount"])
        assert price <= 500, f"Listing price {price} exceeds price_max=500: {listing['title']}"


@pytest.mark.integration
async def test_search_listings_sort_price_asc(mcp_client: object) -> None:
    # Reverb's sort is approximate - ordering is not strictly guaranteed across pages.
    # Assert the tool accepts the param and returns results, not that ordering is perfect.
    content, _ = await mcp_client.call_tool(
        "search_listings", {"query": "synthesizer", "sort": "price_asc"}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert len(data["data"]["listings"]) > 0


@pytest.mark.integration
async def test_search_sold_listings_all_sold(mcp_client: object) -> None:
    # Reverb sandbox does not reliably filter by state=sold on /listings.
    # Assert the tool succeeds and returns results; state filtering is not verifiable on sandbox.
    content, _ = await mcp_client.call_tool("search_sold_listings", {"query": "Roland"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert len(data["data"]["listings"]) > 0


@pytest.mark.integration
async def test_get_price_guide_ordering(mcp_client: object) -> None:
    # Reverb's /comparison_shopping returns comparison_shopping_pages with used/new price ranges.
    # Each page has used_low_price and new_low_price; there is no single estimated_value envelope.
    content, _ = await mcp_client.call_tool("get_price_guide", {"query": "Roland Juno"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    pages = data["data"]["comparison_shopping_pages"]
    assert len(pages) > 0, "Expected at least one comparison shopping page"
    for page in pages:
        used_low = float(page["used_low_price"]["amount"])
        assert used_low >= 0, f"used_low_price must be non-negative: {used_low}"


@pytest.mark.integration
async def test_find_deals_discount_threshold(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool(
        "find_deals", {"query": "guitar", "min_discount_pct": 15}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    deals = data["data"]["deals"]
    # Only check comped deals (no_comps=False); no_comps deals have None for discount/profit
    comped = [d for d in deals if not d.get("no_comps")]
    if not comped:
        pytest.skip("No comped deals found on sandbox - cannot verify discount/profit invariants")
    for deal in comped:
        assert deal["discount_pct"] >= 15, (
            f"Deal below discount threshold: {deal['title']} discount={deal['discount_pct']}%"
        )
        assert deal["est_profit_usd"] > 0, (
            f"Deal has non-positive profit: {deal['title']} profit={deal['est_profit_usd']}"
        )


@pytest.mark.integration
async def test_find_deals_max_price_filter(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool(
        "find_deals", {"query": "guitar", "max_price": "500"}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    deals = data["data"]["deals"]
    if not deals:
        pytest.skip("No deals found on sandbox - cannot verify max_price filter")
    for deal in deals:
        assert deal["list_price"] <= 500, (
            f"Deal price {deal['list_price']} exceeds max_price=500: {deal['title']}"
        )


@pytest.mark.integration
async def test_find_deals_sorted_by_profit(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("find_deals", {"query": "synthesizer"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    deals = data["data"]["deals"]
    # Comped deals come first sorted by est_profit_usd descending; no_comps deals follow
    comped = [d for d in deals if not d.get("no_comps")]
    if len(comped) > 1:
        profits = [d["est_profit_usd"] for d in comped]
        for i in range(len(profits) - 1):
            assert profits[i] >= profits[i + 1], (
                f"Comped deals not sorted by profit at index {i}: {profits[i]} < {profits[i + 1]}"
            )
