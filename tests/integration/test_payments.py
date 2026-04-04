from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_get_payouts_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_payouts", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert isinstance(data["data"]["payouts"], list)


@pytest.mark.integration
async def test_get_payouts_date_range_filter(mcp_client: object) -> None:
    start = "2020-01-01"
    end = "2030-01-01"
    content, _ = await mcp_client.call_tool(
        "get_payouts",
        {"created_start_date": start, "created_end_date": end},
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    for payout in data["data"]["payouts"]:
        created = payout.get("created_at", "")
        assert created >= start, f"Payout created_at {created} before start {start}"
        assert created <= end, f"Payout created_at {created} after end {end}"


@pytest.mark.integration
async def test_get_payout_line_items_returns_list(
    mcp_client: object, payout_id: str
) -> None:
    content, _ = await mcp_client.call_tool(
        "get_payout_line_items", {"payout_id": payout_id}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    # TODO: assert on specific key (e.g. data["data"]["line_items"]) once verified against sandbox
    assert any(isinstance(v, list) for v in data["data"].values()), (
        f"Expected at least one list in line_items response: {data['data']}"
    )


@pytest.mark.integration
async def test_get_order_payments_returns_list(
    mcp_client: object, order_id: str
) -> None:
    content, _ = await mcp_client.call_tool(
        "get_order_payments", {"order_id": order_id}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    # TODO: assert on specific key once verified against sandbox
    assert any(isinstance(v, list) for v in data["data"].values()), (
        f"Expected at least one list in order_payments response: {data['data']}"
    )
