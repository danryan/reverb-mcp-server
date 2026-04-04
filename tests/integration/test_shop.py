from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_get_shop_has_name_and_slug(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_shop", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    shop = data["data"]
    assert shop.get("name"), f"Shop missing name: {shop}"
    assert shop.get("slug"), f"Shop missing slug: {shop}"


@pytest.mark.integration
async def test_get_vacation_status_has_boolean_field(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_vacation_status", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    vacation = data["data"]
    # Reverb returns vacation status as a dict; assert at least one boolean field is present
    bool_fields = [k for k, v in vacation.items() if isinstance(v, bool)]
    assert bool_fields, f"No boolean field in vacation response: {vacation}"


@pytest.mark.integration
async def test_get_messages_returns_conversations(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_messages", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert isinstance(data["data"]["conversations"], list)


@pytest.mark.integration
async def test_get_messages_unread_only(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_messages", {"unread_only": True})
    data = json.loads(content[0].text)
    assert data["success"] is True
    conversations = data["data"]["conversations"]
    for conv in conversations:
        # Reverb conversations use is_read; all returned conversations must be unread
        assert conv["is_read"] is False, (
            f"Read conversation returned with unread_only=True: {conv}"
        )


@pytest.mark.integration
async def test_get_feedback_received_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_feedback_received", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    # TODO: assert on specific key (e.g. data["data"]["feedback"]) once verified against sandbox
    assert any(isinstance(v, list) for v in data["data"].values()), (
        f"Expected at least one list field in feedback response: {data['data']}"
    )


@pytest.mark.integration
async def test_get_feedback_sent_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_feedback_sent", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    # TODO: assert on specific key (e.g. data["data"]["feedback"]) once verified against sandbox
    assert any(isinstance(v, list) for v in data["data"].values()), (
        f"Expected at least one list field in feedback response: {data['data']}"
    )
