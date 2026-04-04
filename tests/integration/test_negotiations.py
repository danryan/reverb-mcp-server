from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_get_negotiations_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_negotiations", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert isinstance(data["data"]["negotiations"], list), (
        f"Expected negotiations list in response: {data['data']}"
    )
