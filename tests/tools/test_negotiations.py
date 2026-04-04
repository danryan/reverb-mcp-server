from __future__ import annotations

from reverb_mcp.exceptions import ReverbAPIError


class TestGetNegotiations:
    """Tests for get_negotiations tool."""

    def test_success(self, mock_client) -> None:
        mock_client.get.return_value = {"negotiations": [{"id": 1}], "total": 1, "_links": {}}

        from reverb_mcp.tools.negotiations import get_negotiations

        result = get_negotiations(mock_client)
        assert result["success"] is True
        assert len(result["data"]["negotiations"]) == 1

    def test_api_error(self, mock_client) -> None:
        mock_client.get.side_effect = ReverbAPIError("Error")

        from reverb_mcp.tools.negotiations import get_negotiations

        result = get_negotiations(mock_client)
        assert result["success"] is False


class TestRespondToOffer:
    """Tests for respond_to_offer tool."""

    def test_accept(self, mock_client) -> None:
        mock_client.post.return_value = {"status": "accepted"}

        from reverb_mcp.tools.negotiations import respond_to_offer

        result = respond_to_offer(mock_client, negotiation_id=123, action="accept")
        assert result["success"] is True
        assert result["data"]["negotiation_id"] == 123
        assert result["data"]["action"] == "accept"

    def test_counter_with_price(self, mock_client) -> None:
        mock_client.post.return_value = {"status": "countered"}

        from reverb_mcp.tools.negotiations import respond_to_offer

        result = respond_to_offer(mock_client, negotiation_id=123, action="counter", counter_price="1100.00")
        assert result["success"] is True
        assert result["data"]["negotiation_id"] == 123
        assert result["data"]["action"] == "counter"

    def test_counter_without_price(self, mock_client) -> None:
        from reverb_mcp.tools.negotiations import respond_to_offer

        result = respond_to_offer(mock_client, negotiation_id=123, action="counter")
        assert result["success"] is False
        assert "counter_price" in result["error"]["message"].lower()

    def test_invalid_action(self, mock_client) -> None:
        from reverb_mcp.tools.negotiations import respond_to_offer

        result = respond_to_offer(mock_client, negotiation_id=123, action="ignore")
        assert result["success"] is False

    def test_missing_negotiation_id(self, mock_client) -> None:
        from reverb_mcp.tools.negotiations import respond_to_offer

        result = respond_to_offer(mock_client, negotiation_id=0, action="accept")
        assert result["success"] is False

    def test_reject(self, mock_client) -> None:
        mock_client.post.return_value = {"status": "rejected"}

        from reverb_mcp.tools.negotiations import respond_to_offer

        result = respond_to_offer(mock_client, negotiation_id=123, action="reject")
        assert result["success"] is True
        assert result["data"]["negotiation_id"] == 123
        assert result["data"]["action"] == "reject"

    def test_api_error(self, mock_client) -> None:
        mock_client.post.side_effect = ReverbAPIError("Error")

        from reverb_mcp.tools.negotiations import respond_to_offer

        result = respond_to_offer(mock_client, negotiation_id=123, action="accept")
        assert result["success"] is False
