from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_get_negotiations_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_negotiations", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    # negotiations key may vary; assert response is a dict with at least one list field
    assert any(isinstance(v, list) for v in data["data"].values()), (
        f"Expected at least one list field in negotiations response: {data['data']}"
    )
