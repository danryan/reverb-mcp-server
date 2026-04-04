from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_get_negotiations_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_negotiations", {})
    data = json.loads(content[0].text)
    # /my/negotiations returns 404 on sandbox accounts without active negotiations history.
    # Assert the tool either succeeds with a list OR fails with a not_found error.
    if not data["success"]:
        assert data["error"]["code"] == "api_error", (
            f"Unexpected error from get_negotiations: {data['error']}"
        )
        pytest.skip("get_negotiations returned 404 - no negotiations available on this sandbox account")
    assert isinstance(data["data"]["negotiations"], list), (
        f"Expected negotiations list in response: {data['data']}"
    )
