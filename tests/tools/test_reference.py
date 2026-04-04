from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from unittest.mock import MagicMock


@pytest.fixture(autouse=True)
def _clear_cache():
    """Clear the reference cache before each test."""
    from reverb_mcp.tools.reference import _cache

    for key in ("categories", "conditions", "shipping_regions", "currencies"):
        _cache.invalidate(key)


class TestGetCategories:
    """Tests for get_categories tool."""

    def test_success(self, mock_client: MagicMock, categories_response: dict[str, Any]) -> None:
        mock_client.get.return_value = categories_response

        from reverb_mcp.tools.reference import get_categories

        result = get_categories(mock_client)

        assert result["success"] is True
        assert "categories" in result["data"]
        assert len(result["data"]["categories"]) == 2
        mock_client.get.assert_called_once_with("/categories/flat")

    def test_cache_hit_skips_api_call(self, mock_client: MagicMock, categories_response: dict[str, Any]) -> None:
        mock_client.get.return_value = categories_response

        from reverb_mcp.tools.reference import get_categories

        # Prime the cache
        get_categories(mock_client)
        mock_client.get.reset_mock()

        # Second call should use cache
        result = get_categories(mock_client)
        assert result["success"] is True
        mock_client.get.assert_not_called()

    def test_api_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbAPIError
        from reverb_mcp.tools.reference import get_categories

        mock_client.get.side_effect = ReverbAPIError("Server error")
        result = get_categories(mock_client)
        assert result["success"] is False
        assert result["error"] is not None


class TestGetListingConditions:
    """Tests for get_listing_conditions tool."""

    def test_success(self, mock_client: MagicMock, conditions_response: dict[str, Any]) -> None:
        mock_client.get.return_value = conditions_response

        from reverb_mcp.tools.reference import get_listing_conditions

        result = get_listing_conditions(mock_client)

        assert result["success"] is True
        assert "conditions" in result["data"]
        assert len(result["data"]["conditions"]) == 2
        mock_client.get.assert_called_once_with("/listing_conditions")

    def test_cache_hit(self, mock_client: MagicMock, conditions_response: dict[str, Any]) -> None:
        mock_client.get.return_value = conditions_response

        from reverb_mcp.tools.reference import get_listing_conditions

        get_listing_conditions(mock_client)
        mock_client.get.reset_mock()

        result = get_listing_conditions(mock_client)
        assert result["success"] is True
        mock_client.get.assert_not_called()

    def test_api_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbAPIError
        from reverb_mcp.tools.reference import get_listing_conditions

        mock_client.get.side_effect = ReverbAPIError("Server error")
        result = get_listing_conditions(mock_client)
        assert result["success"] is False


class TestGetShippingRegions:
    """Tests for get_shipping_regions tool."""

    def test_success(self, mock_client: MagicMock, shipping_regions_response: dict[str, Any]) -> None:
        mock_client.get.return_value = shipping_regions_response

        from reverb_mcp.tools.reference import get_shipping_regions

        result = get_shipping_regions(mock_client)

        assert result["success"] is True
        assert "shipping_regions" in result["data"]
        mock_client.get.assert_called_once_with("/shipping/regions")

    def test_api_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbAPIError
        from reverb_mcp.tools.reference import get_shipping_regions

        mock_client.get.side_effect = ReverbAPIError("Server error")
        result = get_shipping_regions(mock_client)
        assert result["success"] is False


class TestGetCurrencies:
    """Tests for get_currencies tool."""

    def test_success(self, mock_client: MagicMock, currencies_response: dict[str, Any]) -> None:
        mock_client.get.return_value = currencies_response

        from reverb_mcp.tools.reference import get_currencies

        result = get_currencies(mock_client)

        assert result["success"] is True
        assert "currencies" in result["data"]
        mock_client.get.assert_called_once_with("/currencies/listing")

    def test_api_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbAPIError
        from reverb_mcp.tools.reference import get_currencies

        mock_client.get.side_effect = ReverbAPIError("Server error")
        result = get_currencies(mock_client)
        assert result["success"] is False
