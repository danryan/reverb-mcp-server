from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_get_categories(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_categories", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    categories = data["data"]["categories"]
    assert len(categories) > 0
    for cat in categories:
        assert "uuid" in cat, f"Category missing uuid: {cat}"
        assert "name" in cat, f"Category missing name: {cat}"


@pytest.mark.integration
async def test_get_listing_conditions(mcp_client: object) -> None:
    # B-Stock and Mint (with inventory) require account-level eligibility and are
    # absent on standard sandbox accounts - only assert the universally available conditions
    known_uuids = {
        "fbf35668-96a0-4baa-bcde-ab18d6b1b329",  # Non Functioning
        "6a9dfcad-600b-46c8-9e08-ce6e5057921e",  # Poor
        "98777886-76d0-44c8-865e-bb40e669e934",  # Fair
        "f7a3f48c-972a-44c6-b01a-0cd27488d3f6",  # Good
        "ae4d9114-1bd7-4ec5-a4ba-6653af5ac84d",  # Very Good
        "df268ad1-c462-4ba6-b6db-e007e23922ea",  # Excellent
        "ac5b9c1e-dc78-466d-b0b3-7cf712967a48",  # Mint
        "7c3f45de-2ae0-4c81-8400-fdb6b1d74890",  # Brand New
    }
    content, _ = await mcp_client.call_tool("get_listing_conditions", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    conditions = data["data"]["conditions"]
    returned_uuids = {c["uuid"] for c in conditions}
    missing = known_uuids - returned_uuids
    assert not missing, f"Missing expected condition UUIDs: {missing}"


@pytest.mark.integration
async def test_get_shipping_regions(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_shipping_regions", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    regions = data["data"]["shipping_regions"]
    assert len(regions) > 0
    for region in regions:
        assert "name" in region, f"Region missing name: {region}"


@pytest.mark.integration
async def test_get_currencies(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_currencies", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    currencies = data["data"]["currencies"]
    assert len(currencies) > 0
    for currency in currencies:
        # Reverb returns currencies as plain strings (e.g. "USD"), not objects
        assert isinstance(currency, str), f"Expected string currency, got: {currency!r}"
        assert currency, f"Expected non-empty currency string, got: {currency!r}"
