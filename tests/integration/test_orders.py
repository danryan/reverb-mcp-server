from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_get_orders_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_orders", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert isinstance(data["data"]["orders"], list)


@pytest.mark.integration
async def test_get_orders_updated_start_date_filter(mcp_client: object) -> None:
    start_date = "2020-01-01"
    content, _ = await mcp_client.call_tool("get_orders", {"updated_start_date": start_date})
    data = json.loads(content[0].text)
    assert data["success"] is True
    for order in data["data"]["orders"]:
        # ISO8601 strings sort lexicographically - valid as long as Reverb returns UTC timestamps
        assert order["updated_at"] >= start_date, (
            f"Order updated_at {order['updated_at']} is before filter date {start_date}"
        )


@pytest.mark.integration
async def test_get_orders_awaiting_shipment_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_orders_awaiting_shipment", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert isinstance(data["data"]["orders"], list)


@pytest.mark.integration
async def test_get_order_id_matches(mcp_client: object, order_id: str) -> None:
    content, _ = await mcp_client.call_tool("get_order", {"order_id": order_id})
    data = json.loads(content[0].text)
    assert data["success"] is True
    # get_order returns slimmed order; Reverb uses order_number as the primary identifier
    assert str(data["data"].get("id") or data["data"].get("order_number")) == order_id, (
        f"Returned order does not match requested id {order_id}"
    )
