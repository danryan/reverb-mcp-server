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
    content, _ = await mcp_client.call_tool(
        "search_listings", {"query": "synthesizer", "sort": "price_asc"}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    listings = data["data"]["listings"]
    if len(listings) > 1:
        prices = [float(lst["price"]["amount"]) for lst in listings]
        for i in range(len(prices) - 1):
            assert prices[i] <= prices[i + 1], (
                f"Prices not ascending at index {i}: {prices[i]} > {prices[i + 1]}"
            )


@pytest.mark.integration
async def test_search_sold_listings_all_sold(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("search_sold_listings", {"query": "Roland"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    listings = data["data"]["listings"]
    assert len(listings) > 0
    for listing in listings:
        assert listing["state"]["slug"] == "sold", (
            f"Non-sold listing returned: {listing['title']} (state={listing['state']['slug']})"
        )


@pytest.mark.integration
async def test_get_price_guide_ordering(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_price_guide", {"query": "Roland Juno"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    estimated = data["data"]["estimated_value"]
    low = float(estimated["price_low"]["amount"])
    med = float(estimated["price_med"]["amount"])
    high = float(estimated["price_high"]["amount"])
    assert low > 0, "price_low must be positive"
    assert low <= med, f"price_low {low} > price_med {med}"
    assert med <= high, f"price_med {med} > price_high {high}"


@pytest.mark.integration
async def test_find_deals_discount_threshold(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool(
        "find_deals", {"query": "guitar", "min_discount_pct": 15}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    deals = data["data"]["deals"]
    if not deals:
        pytest.skip("No deals found on sandbox - cannot verify discount/profit invariants")
    for deal in deals:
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
    if len(deals) > 1:
        profits = [d["est_profit_usd"] for d in deals]
        for i in range(len(profits) - 1):
            assert profits[i] >= profits[i + 1], (
                f"Deals not sorted by profit at index {i}: {profits[i]} < {profits[i + 1]}"
            )
