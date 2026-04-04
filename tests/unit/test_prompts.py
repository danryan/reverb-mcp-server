from __future__ import annotations

import pytest
from mcp.types import TextContent


class TestListPrompts:
    """Tests for list_all_prompts."""

    def test_returns_four_prompts(self) -> None:
        from reverb_mcp.prompts.templates import list_all_prompts

        prompts = list_all_prompts()
        assert len(prompts) == 4
        names = {p.name for p in prompts}
        assert names == {
            "price_my_item",
            "create_optimized_listing",
            "daily_seller_dashboard",
            "competitive_analysis",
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
