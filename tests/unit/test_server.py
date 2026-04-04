from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import reverb_mcp.server as server_module


class TestServerCreation:
    """Tests for server module setup."""

    def test_creates_fastmcp_server(self) -> None:
        from reverb_mcp.server import mcp

        assert mcp is not None
        assert mcp.name == "reverb"

    def test_tools_registered(self) -> None:
        from reverb_mcp.server import mcp

        tools = mcp._tool_manager.list_tools()
        tool_names = {t.name for t in tools}
        # Spot-check key tools exist
        assert "get_categories" in tool_names
        assert "create_listing" in tool_names
        assert "ship_order" in tool_names
        assert "respond_to_offer" in tool_names
        assert "get_shop" in tool_names
        assert "get_payouts" in tool_names

    def test_has_expected_tool_count(self) -> None:
        from reverb_mcp.server import mcp

        tools = mcp._tool_manager.list_tools()
        # 4 reference + 3 pricing + 1 find_deals + 12 listings + 5 orders
        # + 2 negotiations + 10 shop + 3 payments = 40
        assert len(tools) == 40

    def test_main_calls_run(self) -> None:
        with patch("reverb_mcp.server.mcp") as mock_mcp:
            from reverb_mcp.server import main

            main()
            mock_mcp.run.assert_called_once()

    def test_main_configures_logging(self) -> None:
        with (
            patch("reverb_mcp.server.mcp") as mock_mcp,
            patch("reverb_mcp.server._configure_logging") as mock_log,
        ):
            from reverb_mcp.server import main

            main()
            mock_log.assert_called_once()
            mock_mcp.run.assert_called_once()


class TestToolHandlers:
    """Verify server handler functions call through to tool modules and return JSON."""

    def test_get_categories_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"categories": []}, "error": None}
        with (
            patch("reverb_mcp.server._get_client", return_value=MagicMock()),
            patch("reverb_mcp.server.reference.get_categories", return_value=mock_result) as mock_fn,
        ):
            result = server_module.get_categories()
            assert json.loads(result)["success"] is True
            mock_fn.assert_called_once()

    def test_search_listings_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"listings": [], "total": 0}, "error": None}
        with (
            patch("reverb_mcp.server._get_client", return_value=MagicMock()),
            patch("reverb_mcp.server.pricing.search_listings", return_value=mock_result) as mock_fn,
        ):
            result = server_module.search_listings(query="test")
            assert json.loads(result)["success"] is True
            mock_fn.assert_called_once()

    def test_create_listing_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"id": 1}, "error": None}
        with (
            patch("reverb_mcp.server._get_client", return_value=MagicMock()),
            patch("reverb_mcp.server.listings.create_listing", return_value=mock_result) as mock_fn,
        ):
            result = server_module.create_listing(
                make="Roland",
                model="Juno-106",
                condition_uuid="abc",
                price_amount="100",
                price_currency="USD",
            )
            assert json.loads(result)["success"] is True
            mock_fn.assert_called_once()

    def test_get_orders_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"orders": []}, "error": None}
        with (
            patch("reverb_mcp.server._get_client", return_value=MagicMock()),
            patch("reverb_mcp.server.orders.get_orders", return_value=mock_result) as mock_fn,
        ):
            result = server_module.get_orders()
            assert json.loads(result)["success"] is True
            mock_fn.assert_called_once()

    def test_get_negotiations_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"negotiations": []}, "error": None}
        with (
            patch("reverb_mcp.server._get_client", return_value=MagicMock()),
            patch("reverb_mcp.server.negotiations.get_negotiations", return_value=mock_result) as mock_fn,
        ):
            result = server_module.get_negotiations()
            assert json.loads(result)["success"] is True
            mock_fn.assert_called_once()

    def test_get_shop_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"id": 1}, "error": None}
        with (
            patch("reverb_mcp.server._get_client", return_value=MagicMock()),
            patch("reverb_mcp.server.shop.get_shop", return_value=mock_result) as mock_fn,
        ):
            result = server_module.get_shop()
            assert json.loads(result)["success"] is True
            mock_fn.assert_called_once()

    def test_get_payouts_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"payouts": []}, "error": None}
        with (
            patch("reverb_mcp.server._get_client", return_value=MagicMock()),
            patch("reverb_mcp.server.payments.get_payouts", return_value=mock_result) as mock_fn,
        ):
            result = server_module.get_payouts()
            assert json.loads(result)["success"] is True
            mock_fn.assert_called_once()

    def test_update_listing_has_explicit_params(self) -> None:
        import inspect

        sig = inspect.signature(server_module.update_listing)
        # Must have explicit optional params, not **kwargs
        assert "price_amount" in sig.parameters
        assert "description" in sig.parameters
        assert "condition_uuid" in sig.parameters

    def test_search_sold_listings_accepts_filters(self) -> None:
        import inspect

        sig = inspect.signature(server_module.search_sold_listings)
        assert "category_uuid" in sig.parameters
        assert "price_min" in sig.parameters
        assert "make" in sig.parameters

    def test_send_direct_offer_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"id": 999}, "error": None}
        with (
            patch("reverb_mcp.server._get_client", return_value=MagicMock()),
            patch("reverb_mcp.server.listings.send_direct_offer", return_value=mock_result) as mock_fn,
        ):
            result = server_module.send_direct_offer(
                listing_id=12345,
                price_amount="1200.00",
                price_currency="USD",
            )
            assert json.loads(result)["success"] is True
            mock_fn.assert_called_once()
