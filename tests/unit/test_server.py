from __future__ import annotations

from unittest.mock import patch


class TestServerCreation:
    """Tests for server module setup."""

    def test_creates_fastmcp_server(self) -> None:
        from reverb_mcp.server import mcp

        assert mcp is not None
        assert mcp.name == "reverb-mcp-server"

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
        # 4 reference + 3 pricing + 11 listings + 5 orders
        # + 2 negotiations + 10 shop + 3 payments = 38
        assert len(tools) == 38

    def test_main_calls_run(self) -> None:
        with patch("reverb_mcp.server.mcp") as mock_mcp:
            from reverb_mcp.server import main

            main()
            mock_mcp.run.assert_called_once()
