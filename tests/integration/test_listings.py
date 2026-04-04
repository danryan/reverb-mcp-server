from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_find_my_listings_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("find_my_listings", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert isinstance(data["data"]["listings"], list)


@pytest.mark.integration
async def test_find_my_listings_live_filter(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("find_my_listings", {"state": "live"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    for listing in data["data"]["listings"]:
        assert listing["state"]["slug"] == "live", (
            f"Non-live listing returned with state=live filter: {listing}"
        )


@pytest.mark.integration
async def test_find_my_listings_draft_filter(mcp_client: object, known_listing_id: str) -> None:
    # known_listing_id is requested to ensure a draft exists, but we don't assert its presence
    # in the paginated results - Reverb may not surface a just-created draft immediately.
    # The behavioral assertion is that ALL returned listings have state=draft.
    content, _ = await mcp_client.call_tool("find_my_listings", {"state": "draft"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    for listing in data["data"]["listings"]:
        assert listing["state"]["slug"] == "draft", (
            f"Non-draft listing returned with state=draft filter: {listing}"
        )


@pytest.mark.integration
async def test_get_listing_id_matches(mcp_client: object, known_listing_id: str) -> None:
    content, _ = await mcp_client.call_tool("get_listing", {"listing_id": known_listing_id})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert str(data["data"]["id"]) == known_listing_id, (
        f"Returned listing id {data['data']['id']} != requested {known_listing_id}"
    )
