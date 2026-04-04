from __future__ import annotations

import pytest
from mcp.types import TextContent


class TestListPrompts:
    """Tests for list_all_prompts."""

    def test_returns_six_prompts(self) -> None:
        from reverb_mcp.prompts.templates import list_all_prompts

        prompts = list_all_prompts()
        assert len(prompts) == 6
        names = {p.name for p in prompts}
        assert names == {
            "price_my_item",
            "create_optimized_listing",
            "daily_seller_dashboard",
            "competitive_analysis",
            "find_arbitrage_deals",
            "scan_my_listings_for_underpricing",
        }

    def test_price_my_item_has_required_args(self) -> None:
        from reverb_mcp.prompts.templates import list_all_prompts

        prompts = list_all_prompts()
        price_prompt = next(p for p in prompts if p.name == "price_my_item")
        assert price_prompt.arguments is not None
        required = {a.name for a in price_prompt.arguments if a.required}
        assert "make" in required
        assert "model" in required

    def test_daily_seller_dashboard_no_args(self) -> None:
        from reverb_mcp.prompts.templates import list_all_prompts

        prompts = list_all_prompts()
        dashboard = next(p for p in prompts if p.name == "daily_seller_dashboard")
        assert dashboard.arguments is None or len(dashboard.arguments) == 0


class TestGetPromptBody:
    """Tests for get_prompt_body (plain string)."""

    def test_price_my_item(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("price_my_item", {"make": "Roland", "model": "Juno-106"})
        assert isinstance(body, str)
        assert "Roland" in body
        assert "Juno-106" in body

    def test_create_optimized_listing(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body(
            "create_optimized_listing",
            {"make": "Moog", "model": "Subsequent 37", "condition": "Excellent", "price": "1500"},
        )
        assert "Moog" in body

    def test_daily_seller_dashboard(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("daily_seller_dashboard", {})
        assert "dashboard" in body.lower()

    def test_competitive_analysis(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("competitive_analysis", {"make": "Korg", "model": "Minilogue"})
        assert "Korg" in body

    def test_unknown_prompt_raises(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        with pytest.raises(ValueError, match="Unknown prompt"):
            get_prompt_body("nonexistent", {})


class TestGetPrompt:
    """Tests for get_prompt (MCP types wrapper)."""

    def test_returns_get_prompt_result(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt

        result = get_prompt("price_my_item", {"make": "Roland", "model": "Juno-106"})
        assert len(result.messages) > 0
        content = result.messages[0].content
        assert isinstance(content, TextContent)
        assert "Roland" in content.text


class TestFindArbitrageDeals:
    """Tests for find_arbitrage_deals prompt."""

    def test_in_list(self) -> None:
        from reverb_mcp.prompts.templates import list_all_prompts

        names = {p.name for p in list_all_prompts()}
        assert "find_arbitrage_deals" in names

    def test_keyword_mode_body(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("find_arbitrage_deals", {"query": "Roland JX-08"})
        assert isinstance(body, str)
        assert "Roland JX-08" in body
        assert "search_listings" in body
        assert "search_sold_listings" in body
        assert "median" in body

    def test_category_mode_body(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("find_arbitrage_deals", {"category_uuid": "Synthesizers"})
        assert "Synthesizers" in body
        assert "sort" in body
        assert "get_categories" in body

    def test_keyword_mode_with_condition(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body(
            "find_arbitrage_deals",
            {"query": "Korg Minilogue", "condition": "Excellent"},
        )
        assert "Excellent" in body

    def test_custom_min_discount_pct(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("find_arbitrage_deals", {"query": "Moog", "min_discount_pct": "20"})
        assert "20" in body

    def test_no_args_returns_error_string(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("find_arbitrage_deals", {})
        assert "error" in body.lower()
        assert "query" in body.lower() or "category_uuid" in body.lower()

    def test_both_query_and_category_mode_body(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body(
            "find_arbitrage_deals",
            {"query": "Roland JX-08", "category_uuid": "Synthesizers"},
        )
        assert "Roland JX-08" in body
        assert "Synthesizers" in body
        assert "get_categories" in body


class TestScanMyListingsForUnderpricing:
    """Tests for scan_my_listings_for_underpricing prompt."""

    def test_in_list(self) -> None:
        from reverb_mcp.prompts.templates import list_all_prompts

        names = {p.name for p in list_all_prompts()}
        assert "scan_my_listings_for_underpricing" in names

    def test_basic_body(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("scan_my_listings_for_underpricing", {})
        assert isinstance(body, str)
        assert "find_my_listings" in body
        assert "search_sold_listings" in body
        assert "median" in body
        assert "days" in body.lower()

    def test_category_filter_appears_in_body(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body(
            "scan_my_listings_for_underpricing", {"category": "Synthesizers"}
        )
        assert "Synthesizers" in body

    def test_custom_min_gap_pct(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body(
            "scan_my_listings_for_underpricing", {"min_gap_pct": "5"}
        )
        assert "5" in body

    def test_default_min_gap_pct(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("scan_my_listings_for_underpricing", {})
        assert "10" in body
