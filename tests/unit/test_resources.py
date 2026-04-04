from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


def _load_fixture(name: str) -> dict[str, Any]:
    with (FIXTURES_DIR / name).open() as f:
        return json.load(f)


@pytest.fixture
def mock_client():
    return MagicMock()


class TestListResources:
    """Tests for list_resources."""

    def test_returns_four_resources(self) -> None:
        from reverb_mcp.resources.provider import list_all_resources

        resources = list_all_resources()
        assert len(resources) == 4
        uris = {str(r.uri) for r in resources}
        assert "reverb://shop/profile" in uris
        assert "reverb://reference/conditions" in uris
        assert "reverb://reference/categories" in uris
        assert "reverb://reference/shipping-regions" in uris


class TestReadShopProfile:
    """Tests for reading shop profile resource."""

    def test_read_shop_profile(self, mock_client) -> None:
        mock_client.get.return_value = {"id": 1, "name": "Test Shop"}

        from reverb_mcp.resources.provider import read_resource

        content = read_resource("reverb://shop/profile", mock_client)
        parsed = json.loads(content)
        assert parsed["name"] == "Test Shop"


class TestReadReferenceResources:
    """Tests for reading cached reference resources."""

    def test_read_conditions(self, mock_client) -> None:
        mock_client.get.return_value = _load_fixture("conditions.json")

        from reverb_mcp.resources.provider import read_resource

        content = read_resource("reverb://reference/conditions", mock_client)
        parsed = json.loads(content)
        assert "conditions" in parsed

    def test_read_categories(self, mock_client) -> None:
        mock_client.get.return_value = _load_fixture("categories.json")

        from reverb_mcp.resources.provider import read_resource

        content = read_resource("reverb://reference/categories", mock_client)
        parsed = json.loads(content)
        assert "categories" in parsed

    def test_read_shipping_regions(self, mock_client) -> None:
        mock_client.get.return_value = _load_fixture("shipping_regions.json")

        from reverb_mcp.resources.provider import read_resource

        content = read_resource("reverb://reference/shipping-regions", mock_client)
        parsed = json.loads(content)
        assert "shipping_regions" in parsed

    def test_unknown_uri_raises(self, mock_client) -> None:
        from reverb_mcp.resources.provider import read_resource

        with pytest.raises(ValueError, match="Unknown resource"):
            read_resource("reverb://unknown/thing", mock_client)
