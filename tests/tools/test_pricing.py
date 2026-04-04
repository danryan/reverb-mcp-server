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

    @staticmethod
    def _price_guide(mid: str) -> dict[str, Any]:
        lo = str(round(float(mid) * 0.8, 2))
        hi = str(round(float(mid) * 1.2, 2))
        return {
            "success": True,
            "data": {
                "estimated_value": {
                    "price_low": {"amount": lo, "currency": "USD"},
                    "price_med": {"amount": mid, "currency": "USD"},
                    "price_high": {"amount": hi, "currency": "USD"},
                }
            },
            "error": None,
        }

    def test_success_returns_deal(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        active = [self._listing(1, "Make Noise", "Morphagene", "350.00")]

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch("reverb_mcp.tools.pricing.get_price_guide", return_value=self._price_guide("460.00"))

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, category_uuid="eurorack-uuid")

        assert result["success"] is True
        assert len(result["data"]["deals"]) == 1
        deal = result["data"]["deals"][0]
        assert deal["list_price"] == 350.0
        assert deal["market_price"] == 460.0
        assert deal["discount_pct"] >= 15.0
        assert deal["est_profit_usd"] >= 20.0
        assert deal["competition_count"] == 1

    def test_missing_query_and_category_uuid(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client)

        assert result["success"] is False
        assert result["error"] is not None

    def test_thin_market_returns_cheapest_with_no_comps_flag(
        self, mock_client: MagicMock, mocker: MockerFixture
    ) -> None:
        """No price guide data: return cheapest listing in deals with no_comps=True."""
        active = [self._listing(1, "Obscure", "Module", "300.00")]
        no_data = {"success": True, "data": {"estimated_value": None}, "error": None}

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch("reverb_mcp.tools.pricing.get_price_guide", return_value=no_data)

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, query="Obscure Module")

        assert result["success"] is True
        deals = result["data"]["deals"]
        assert len(deals) == 1
        assert deals[0]["no_comps"] is True
        assert deals[0]["list_price"] == 300.0
        assert deals[0]["market_price"] is None
        assert deals[0]["discount_pct"] is None
        assert deals[0]["est_profit_usd"] is None
        assert result["data"]["thin_market_fallbacks"] == 1

    def test_no_deals_above_threshold(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        active = [self._listing(1, "Make Noise", "Maths", "255.00")]

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch("reverb_mcp.tools.pricing.get_price_guide", return_value=self._price_guide("260.00"))

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, query="Make Noise Maths")

        assert result["success"] is True
        assert result["data"]["deals"] == []

    def test_custom_min_discount_pct(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        active = [self._listing(1, "Make Noise", "Maths", "250.00")]

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch("reverb_mcp.tools.pricing.get_price_guide", return_value=self._price_guide("278.00"))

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

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch(
            "reverb_mcp.tools.pricing.get_price_guide",
            side_effect=[self._price_guide("400.00"), self._price_guide("500.00")],
        )

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, category_uuid="uuid")

        assert result["success"] is True
        deals = result["data"]["deals"]
        assert len(deals) == 2
        # Braids profit: 500*0.923-200=261.5 > Morphagene: 400*0.923-300=69.2
        assert deals[0]["make"] == "Mutable Instruments"
        assert deals[1]["make"] == "Make Noise"

    def test_listings_without_make_or_model_skipped(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        """Listings missing make or model field must be silently skipped."""
        active = [
            self._listing(1, "Make Noise", "Morphagene", "350.00"),
            {**self._listing(2, "", "Morphagene", "300.00")},  # empty make
            {**self._listing(3, "Make Noise", "", "300.00")},  # empty model
        ]

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch("reverb_mcp.tools.pricing.get_price_guide", return_value=self._price_guide("460.00"))

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, category_uuid="uuid")

        assert result["success"] is True
        assert result["data"]["total_scanned"] == 3
        assert len(result["data"]["deals"]) == 1

    def test_multiple_listings_same_make_model_one_price_guide_fetch(
        self, mock_client: MagicMock, mocker: MockerFixture
    ) -> None:
        """Two active listings with the same make+model must share a single price guide fetch."""
        active = [
            self._listing(1, "Intellijel", "Sealegs", "320.00"),
            self._listing(2, "Intellijel", "Sealegs", "310.00"),
        ]

        mock_search = mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mock_guide = mocker.patch("reverb_mcp.tools.pricing.get_price_guide", return_value=self._price_guide("420.00"))

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, category_uuid="uuid")

        assert result["success"] is True
        assert len(result["data"]["deals"]) == 2
        mock_guide.assert_called_once()
        mock_search.assert_called_once()
        assert result["data"]["deals"][0]["competition_count"] == 2

    def test_price_guide_failure_skips_item(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        """A price guide failure for one make+model skips that item without failing overall."""
        active = [
            self._listing(1, "Make Noise", "Morphagene", "300.00"),
            self._listing(2, "Mutable Instruments", "Braids", "200.00"),
        ]
        guide_err = {"success": False, "data": {}, "error": {"code": "api_error", "message": "timeout"}}

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch(
            "reverb_mcp.tools.pricing.get_price_guide",
            side_effect=[guide_err, self._price_guide("500.00")],
        )

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, category_uuid="uuid")

        assert result["success"] is True
        assert len(result["data"]["deals"]) == 1
        assert result["data"]["deals"][0]["make"] == "Mutable Instruments"

    def test_result_metadata_fields(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        """total_scanned, total_deals, and thin_market_fallbacks are present and accurate."""
        active = [
            self._listing(1, "Make Noise", "Morphagene", "300.00"),
            self._listing(2, "Obscure", "Module", "100.00"),
        ]
        no_data = {"success": True, "data": {"estimated_value": None}, "error": None}

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch(
            "reverb_mcp.tools.pricing.get_price_guide",
            side_effect=[self._price_guide("450.00"), no_data],
        )

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, category_uuid="uuid")

        assert result["success"] is True
        data = result["data"]
        assert data["total_scanned"] == 2
        assert data["total_deals"] == 1  # only comped deals count
        assert data["thin_market_fallbacks"] == 1
        # thin-market item still appears in deals with no_comps=True
        no_comps = [d for d in data["deals"] if d["no_comps"]]
        assert len(no_comps) == 1

    def test_condition_passed_to_active_search_only(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        """condition is forwarded to search_listings; get_price_guide takes only query."""
        active = [self._listing(1, "Make Noise", "Morphagene", "350.00", condition="Excellent")]

        mock_search = mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mock_guide = mocker.patch("reverb_mcp.tools.pricing.get_price_guide", return_value=self._price_guide("460.00"))

        from reverb_mcp.tools.pricing import find_deals

        find_deals(mock_client, category_uuid="uuid", condition="excellent")

        _, search_kwargs = mock_search.call_args
        assert search_kwargs.get("condition") == "excellent"

        _, guide_kwargs = mock_guide.call_args
        assert "condition" not in guide_kwargs

    def test_thin_market_one_deal_per_make_model(self, mock_client: MagicMock, mocker: MockerFixture) -> None:
        """Multiple thin-market listings for the same make+model yield only the cheapest one in deals."""
        active = [
            self._listing(1, "Obscure", "Module", "300.00"),
            self._listing(2, "Obscure", "Module", "250.00"),
            self._listing(3, "Obscure", "Module", "280.00"),
        ]
        no_data = {"success": True, "data": {"estimated_value": None}, "error": None}

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch("reverb_mcp.tools.pricing.get_price_guide", return_value=no_data)

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, query="Obscure Module")

        assert result["success"] is True
        no_comps = [d for d in result["data"]["deals"] if d["no_comps"]]
        assert len(no_comps) == 1
        assert no_comps[0]["list_price"] == 250.0
        assert no_comps[0]["id"] == 2

    def test_thin_market_deals_sorted_by_price_after_comped_deals(
        self, mock_client: MagicMock, mocker: MockerFixture
    ) -> None:
        """Thin-market entries appear after comped deals, sorted by price ascending."""
        active = [
            self._listing(1, "Alpha", "One", "200.00"),
            self._listing(2, "Beta", "Two", "100.00"),
            self._listing(3, "Gamma", "Three", "150.00"),
        ]
        no_data = {"success": True, "data": {"estimated_value": None}, "error": None}

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch("reverb_mcp.tools.pricing.get_price_guide", return_value=no_data)

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, query="stuff")

        no_comps = [d for d in result["data"]["deals"] if d["no_comps"]]
        prices = [d["list_price"] for d in no_comps]
        assert prices == sorted(prices)

    def test_no_comps_flag_absent_when_price_guide_available(
        self, mock_client: MagicMock, mocker: MockerFixture
    ) -> None:
        """Deals with price guide data must have no_comps=False."""
        active = [self._listing(1, "Make Noise", "Morphagene", "350.00")]

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        mocker.patch("reverb_mcp.tools.pricing.get_price_guide", return_value=self._price_guide("460.00"))

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, category_uuid="uuid")

        assert result["success"] is True
        for deal in result["data"]["deals"]:
            assert deal["no_comps"] is False

    def test_comped_deals_precede_no_comps_entries_in_mixed_result(
        self, mock_client: MagicMock, mocker: MockerFixture
    ) -> None:
        """In a mixed result, comped deals (no_comps=False) appear before thin-market entries (no_comps=True)."""
        active = [
            self._listing(1, "Make Noise", "Morphagene", "350.00"),
            self._listing(2, "Obscure", "Module", "100.00"),
        ]
        no_data = {"success": True, "data": {"estimated_value": None}, "error": None}

        mocker.patch("reverb_mcp.tools.pricing.search_listings", return_value=self._ok(active))
        # side_effect order matches dict insertion order of groups (Python 3.7+):
        # Make Noise is inserted first, Obscure second.
        mocker.patch(
            "reverb_mcp.tools.pricing.get_price_guide",
            side_effect=[self._price_guide("460.00"), no_data],
        )

        from reverb_mcp.tools.pricing import find_deals

        result = find_deals(mock_client, category_uuid="uuid")

        assert result["success"] is True
        deals = result["data"]["deals"]
        assert len(deals) == 2
        # comped deal first
        assert deals[0]["no_comps"] is False
        assert deals[0]["make"] == "Make Noise"
        # thin-market entry second
        assert deals[1]["no_comps"] is True
        assert deals[1]["make"] == "Obscure"
