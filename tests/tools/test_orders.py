from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from reverb_mcp.exceptions import ReverbAPIError

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


def _load_fixture(name: str) -> dict[str, Any]:
    with (FIXTURES_DIR / name).open() as f:
        return json.load(f)


@pytest.fixture
def mock_client():
    return MagicMock()


@pytest.fixture
def order_data():
    return _load_fixture("order.json")


class TestGetOrders:
    """Tests for get_orders tool."""

    def test_success(self, mock_client) -> None:
        mock_client.get.return_value = {"orders": [], "total": 0, "_links": {}}

        from reverb_mcp.tools.orders import get_orders

        result = get_orders(mock_client)
        assert result["success"] is True
        assert "orders" in result["data"]

    def test_with_date_filters(self, mock_client) -> None:
        mock_client.get.return_value = {"orders": [], "total": 0, "_links": {}}

        from reverb_mcp.tools.orders import get_orders

        result = get_orders(
            mock_client,
            updated_start_date="2024-01-01",
            updated_end_date="2024-01-31",
        )
        assert result["success"] is True

    def test_api_error(self, mock_client) -> None:
        mock_client.get.side_effect = ReverbAPIError("Server error")

        from reverb_mcp.tools.orders import get_orders

        result = get_orders(mock_client)
        assert result["success"] is False


class TestGetOrdersAwaitingShipment:
    """Tests for get_orders_awaiting_shipment tool."""

    def test_success(self, mock_client) -> None:
        mock_client.get.return_value = {
            "orders": [{"order_number": "123"}],
            "total": 1,
            "_links": {},
        }

        from reverb_mcp.tools.orders import get_orders_awaiting_shipment

        result = get_orders_awaiting_shipment(mock_client)
        assert result["success"] is True
        assert len(result["data"]["orders"]) == 1


class TestGetOrder:
    """Tests for get_order tool."""

    def test_success(self, mock_client, order_data) -> None:
        mock_client.get.return_value = order_data

        from reverb_mcp.tools.orders import get_order

        result = get_order(mock_client, order_id="98765")
        assert result["success"] is True

    def test_missing_order_id(self, mock_client) -> None:
        from reverb_mcp.tools.orders import get_order

        result = get_order(mock_client, order_id="")
        assert result["success"] is False


class TestShipOrder:
    """Tests for ship_order tool."""

    def test_success(self, mock_client) -> None:
        mock_client.post.return_value = {"status": "shipped"}

        from reverb_mcp.tools.orders import ship_order

        result = ship_order(
            mock_client,
            order_id="98765",
            provider="UPS",
            tracking_number="1Z999AA10123456784",
        )
        assert result["success"] is True

    def test_missing_required_params(self, mock_client) -> None:
        from reverb_mcp.tools.orders import ship_order

        result = ship_order(mock_client, order_id="98765", provider="", tracking_number="123")
        assert result["success"] is False

    def test_with_send_notification(self, mock_client) -> None:
        mock_client.post.return_value = {"status": "shipped"}

        from reverb_mcp.tools.orders import ship_order

        ship_order(
            mock_client,
            order_id="98765",
            provider="UPS",
            tracking_number="1Z999",
            send_notification=True,
        )
        payload = mock_client.post.call_args[1]["json_body"]
        assert payload["send_notification"] is True

    def test_api_error(self, mock_client) -> None:
        mock_client.post.side_effect = ReverbAPIError("Error")

        from reverb_mcp.tools.orders import ship_order

        result = ship_order(mock_client, order_id="1", provider="UPS", tracking_number="123")
        assert result["success"] is False


class TestMarkPickedUp:
    """Tests for mark_picked_up tool."""

    def test_success(self, mock_client) -> None:
        mock_client.post.return_value = {"status": "picked_up"}

        from reverb_mcp.tools.orders import mark_picked_up

        result = mark_picked_up(mock_client, order_id="98765")
        assert result["success"] is True

    def test_missing_order_id(self, mock_client) -> None:
        from reverb_mcp.tools.orders import mark_picked_up

        result = mark_picked_up(mock_client, order_id="")
        assert result["success"] is False
