from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

from reverb_mcp.exceptions import ReverbAPIError

if TYPE_CHECKING:
    from unittest.mock import MagicMock

    from pytest_mock import MockerFixture


@pytest.fixture(autouse=True)
def clear_pricing_cache() -> None:
    """Clear the pricing module cache between tests."""
    from reverb_mcp.tools import pricing

    pricing._cache._store.clear()


class TestSearchListings:
    """Tests for search_listings tool."""

    def test_success(self, mock_client: MagicMock, search_listings_response: dict[str, Any]) -> None:
        mock_client.get.return_value = search_listings_response

        from reverb_mcp.tools.pricing import search_listings

        result = search_listings(mock_client, query="Roland Juno-106")

        assert result["success"] is True
        assert "listings" in result["data"]
        assert len(result["data"]["listings"]) == 2

    def test_missing_query(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.pricing import search_listings

        result = search_listings(mock_client, query="")
        assert result["success"] is False
        assert result["error"] is not None
        assert "query" in result["error"].get("message", "").lower()

    def test_category_uuid_without_query(
        self, mock_client: MagicMock, search_listings_response: dict[str, Any]
    ) -> None:
        mock_client.get.return_value = search_listings_response

        from reverb_mcp.tools.pricing import search_listings

        result = search_listings(mock_client, category_uuid="abc-123")
        assert result["success"] is True
        assert "listings" in result["data"]

    def test_no_args_returns_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.pricing import search_listings

        result = search_listings(mock_client)
        assert result["success"] is False
        assert result["error"] is not None

    def test_no_page_param(self) -> None:
        """search_listings no longer accepts a page param - uses paginate_all."""
        import inspect

        from reverb_mcp.tools.pricing import search_listings

        sig = inspect.signature(search_listings)
        assert "page" not in sig.parameters

    def test_result_has_total_not_pages(self, mock_client: MagicMock, search_listings_response: dict[str, Any]) -> None:
        mock_client.get.return_value = search_listings_response

        from reverb_mcp.tools.pricing import search_listings

        result = search_listings(mock_client, query="Roland")
        assert "total" in result["data"]
        assert "total_pages" not in result["data"]
        assert "current_page" not in result["data"]

    def test_second_call_uses_cache(self, mock_client: MagicMock, search_listings_response: dict[str, Any]) -> None:
        mock_client.get.return_value = search_listings_response

        from reverb_mcp.tools.pricing import search_listings

        search_listings(mock_client, query="Juno")
        search_listings(mock_client, query="Juno")
        mock_client.get.assert_called_once()  # second call served from cache

    def test_api_error(self, mock_client: MagicMock) -> None:
        mock_client.get.side_effect = ReverbAPIError("Server error")

        from reverb_mcp.tools.pricing import search_listings

        result = search_listings(mock_client, query="Juno")
        assert result["success"] is False


class TestSearchSoldListings:
    """Tests for search_sold_listings."""

    def test_forces_state_sold(self, mock_client: MagicMock, sold_listings_response: dict[str, Any]) -> None:
        mock_client.get.return_value = sold_listings_response

        from reverb_mcp.tools.pricing import search_sold_listings

        result = search_sold_listings(mock_client, query="Roland Juno-106")

        assert result["success"] is True
        call_args = mock_client.get.call_args
        params = call_args[1].get("params", {})
        assert params.get("state") == "sold"

    def test_missing_query(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.pricing import search_sold_listings

        result = search_sold_listings(mock_client, query="")
        assert result["success"] is False

    def test_second_call_uses_cache(self, mock_client: MagicMock, sold_listings_response: dict[str, Any]) -> None:
        mock_client.get.return_value = sold_listings_response

        from reverb_mcp.tools.pricing import search_sold_listings

        search_sold_listings(mock_client, query="Juno")
        search_sold_listings(mock_client, query="Juno")
        mock_client.get.assert_called_once()


class TestGetPriceGuide:
    """Tests for get_price_guide tool."""

    def test_success(self, mock_client: MagicMock, price_guide_response: dict[str, Any]) -> None:
        mock_client.get.return_value = price_guide_response

        from reverb_mcp.tools.pricing import get_price_guide

        result = get_price_guide(mock_client, query="Roland Juno-106")

        assert result["success"] is True
        assert "estimated_value" in result["data"]

    def test_missing_query(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.pricing import get_price_guide

        result = get_price_guide(mock_client, query="")
        assert result["success"] is False

    def test_api_error(self, mock_client: MagicMock) -> None:
        mock_client.get.side_effect = ReverbAPIError("Server error")

        from reverb_mcp.tools.pricing import get_price_guide

        result = get_price_guide(mock_client, query="Juno")
        assert result["success"] is False

    def test_second_call_uses_cache(self, mock_client: MagicMock, price_guide_response: dict[str, Any]) -> None:
        mock_client.get.return_value = price_guide_response

        from reverb_mcp.tools.pricing import get_price_guide

        get_price_guide(mock_client, query="Juno")
        get_price_guide(mock_client, query="Juno")
        mock_client.get.assert_called_once()


class TestFindDeals:
    """Tests for find_deals tool."""

    @staticmethod
    def _listing(
        id_: int,
        make: str,
        model: str,
        price: str,
        condition: str = "Excellent",
    ) -> dict[str, Any]:
        return {
            "id": id_,
            "make": make,
            "model": model,
            "title": f"{make} {model}",
            "condition": {"display_name": condition, "uuid": "df268ad1"},
            "price": {"amount": price, "currency": "USD"},
            "inventory": 1,
            "state": {"slug": "live"},
            "slug": f"{make}-{model}-{id_}".lower().replace(" ", "-"),
        }

    @staticmethod
    def _ok(listings: list[dict[str, Any]]) -> dict[str, Any]:
        return {"success": True, "data": {"listings": listings, "total": len(listings)}, "error": None}

    def test_success_returns_deal(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        active = [self._listing(1, "Make Noise", "Morphagene", "350.00")]
        comps = [self._listing(10 + i, "Make Noise", "Morphagene", str(460 + i * 5)) for i in range(6)]

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch("reverb_mcp.tools.pricing.search_sold_listings", return_value=self._ok(comps))

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, category_uuid="eurorack-uuid")

        assert result["success"] is True
        assert len(result["data"]["deals"]) == 1
        deal = result["data"]["deals"][0]
        assert deal["list_price"] == 350.0
        assert deal["discount_pct"] >= 15.0
        assert deal["est_profit_usd"] >= 20.0
        assert deal["comps_count"] == 6

    def test_missing_query_and_category_uuid(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client)

        assert result["success"] is False
        assert result["error"] is not None

    def test_thin_market_skipped(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        active = [self._listing(1, "Obscure", "Module", "300.00")]
        comps = [self._listing(10 + i, "Obscure", "Module", "400.00") for i in range(3)]  # <5

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch("reverb_mcp.tools.pricing.search_sold_listings", return_value=self._ok(comps))

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, query="Obscure Module")

        assert result["success"] is True
        assert result["data"]["deals"] == []
        assert result["data"]["skipped_thin_market"] == 1

    def test_no_deals_above_threshold(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        active = [self._listing(1, "Make Noise", "Maths", "255.00")]
        comps = [self._listing(10 + i, "Make Noise", "Maths", "260.00") for i in range(6)]

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch("reverb_mcp.tools.pricing.search_sold_listings", return_value=self._ok(comps))

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, query="Make Noise Maths")

        assert result["success"] is True
        assert result["data"]["deals"] == []

    def test_custom_min_discount_pct(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        active = [self._listing(1, "Make Noise", "Maths", "250.00")]
        comps = [self._listing(10 + i, "Make Noise", "Maths", "278.00") for i in range(6)]  # ~10% below

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch("reverb_mcp.tools.pricing.search_sold_listings", return_value=self._ok(comps))

        from reverb_mcp.tools.pricing import find_deals

        result_15 = find_deals(mock_client, query="Make Noise Maths", min_discount_pct=15, min_profit_usd=0.0)
        result_5 = find_deals(mock_client, query="Make Noise Maths", min_discount_pct=5, min_profit_usd=0.0)

        assert result_15["data"]["deals"] == []
        assert len(result_5["data"]["deals"]) == 1

    def test_active_listings_api_error(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        mocker.patch(
            "reverb_mcp.tools.pricing.search_listings",
            return_value={"success": False, "data": {}, "error": {"code": "api_error", "message": "failed"}},
        )

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, category_uuid="uuid")

        assert result["success"] is False

    def test_deals_sorted_by_profit_desc(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        active = [
            self._listing(1, "Make Noise", "Morphagene", "300.00"),
            self._listing(2, "Mutable Instruments", "Braids", "200.00"),
        ]
        morphagene_comps = [self._listing(10 + i, "Make Noise", "Morphagene", "400.00") for i in range(6)]
        braids_comps = [self._listing(20 + i, "Mutable Instruments", "Braids", "500.00") for i in range(6)]

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch(
            "reverb_mcp.tools.pricing.search_sold_listings",
            side_effect=[self._ok(morphagene_comps), self._ok(braids_comps)],
        )

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, category_uuid="uuid")

        assert result["success"] is True
        deals = result["data"]["deals"]
        assert len(deals) == 2
        # Braids profit: 500*0.923-200=261.5 > Morphagene: 400*0.923-300=69.2
        assert deals[0]["make"] == "Mutable Instruments"
        assert deals[1]["make"] == "Make Noise"
