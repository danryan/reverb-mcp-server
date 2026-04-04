from __future__ import annotations

from reverb_mcp.exceptions import ReverbAPIError


class TestGetPayouts:
    def test_success(self, mock_client) -> None:
        mock_client.get.return_value = {"payouts": [{"id": 1}], "_links": {}}
        from reverb_mcp.tools.payments import get_payouts

        result = get_payouts(mock_client)
        assert result["success"] is True
        assert len(result["data"]["payouts"]) == 1

    def test_with_date_filters(self, mock_client) -> None:
        mock_client.get.return_value = {"payouts": [], "_links": {}}
        from reverb_mcp.tools.payments import get_payouts

        get_payouts(mock_client, created_start_date="2024-01-01", created_end_date="2024-01-31")
        params = mock_client.get.call_args[1].get("params", {})
        assert params.get("created_start_date") == "2024-01-01"

    def test_api_error(self, mock_client) -> None:
        mock_client.get.side_effect = ReverbAPIError("Error")
        from reverb_mcp.tools.payments import get_payouts

        result = get_payouts(mock_client)
        assert result["success"] is False


class TestGetPayoutLineItems:
    def test_success(self, mock_client) -> None:
        mock_client.get.return_value = {"line_items": [{"id": 1}], "total": 1, "_links": {}}
        from reverb_mcp.tools.payments import get_payout_line_items

        result = get_payout_line_items(mock_client, payout_id="123")
        assert result["success"] is True
        assert len(result["data"]["line_items"]) == 1
        assert result["data"]["total"] == 1

    def test_missing_payout_id(self, mock_client) -> None:
        from reverb_mcp.tools.payments import get_payout_line_items

        result = get_payout_line_items(mock_client, payout_id="")
        assert result["success"] is False

    def test_api_error(self, mock_client) -> None:
        mock_client.get.side_effect = ReverbAPIError("Error")
        from reverb_mcp.tools.payments import get_payout_line_items

        result = get_payout_line_items(mock_client, payout_id="123")
        assert result["success"] is False


class TestGetOrderPayments:
    def test_success(self, mock_client) -> None:
        mock_client.get.return_value = {"payments": [{"id": 1}], "total": 1, "_links": {}}
        from reverb_mcp.tools.payments import get_order_payments

        result = get_order_payments(mock_client, order_id="456")
        assert result["success"] is True
        assert len(result["data"]["payments"]) == 1
        assert result["data"]["total"] == 1

    def test_missing_order_id(self, mock_client) -> None:
        from reverb_mcp.tools.payments import get_order_payments

        result = get_order_payments(mock_client, order_id="")
        assert result["success"] is False
