from __future__ import annotations

from reverb_mcp.exceptions import ReverbAPIError


class TestGetShop:
    def test_success(self, mock_client) -> None:
        mock_client.get.return_value = {"id": 1, "name": "My Shop"}
        from reverb_mcp.tools.shop import get_shop

        result = get_shop(mock_client)
        assert result["success"] is True
        assert result["data"]["name"] == "My Shop"

    def test_api_error(self, mock_client) -> None:
        mock_client.get.side_effect = ReverbAPIError("Error")
        from reverb_mcp.tools.shop import get_shop

        result = get_shop(mock_client)
        assert result["success"] is False


class TestVacationMode:
    def test_enable(self, mock_client) -> None:
        mock_client.post.return_value = {"vacation": True}
        from reverb_mcp.tools.shop import enable_vacation_mode

        result = enable_vacation_mode(mock_client)
        assert result["success"] is True
        assert result["data"]["vacation"] is True
        mock_client.post.assert_called_once_with("/shop/vacation")

    def test_disable(self, mock_client) -> None:
        mock_client.delete.return_value = {}
        from reverb_mcp.tools.shop import disable_vacation_mode

        result = disable_vacation_mode(mock_client)
        assert result["success"] is True
        assert result["data"]["vacation"] is False
        mock_client.delete.assert_called_once_with("/shop/vacation")

    def test_get_status(self, mock_client) -> None:
        mock_client.get.return_value = {"vacation": False}
        from reverb_mcp.tools.shop import get_vacation_status

        result = get_vacation_status(mock_client)
        assert result["success"] is True
        assert "vacation" in result["data"]


class TestMessages:
    def test_get_messages(self, mock_client) -> None:
        mock_client.get.return_value = {"conversations": [{"id": 1}], "_links": {}}
        from reverb_mcp.tools.shop import get_messages

        result = get_messages(mock_client)
        assert result["success"] is True

    def test_get_messages_unread_only(self, mock_client) -> None:
        mock_client.get.return_value = {"conversations": [], "_links": {}}
        from reverb_mcp.tools.shop import get_messages

        get_messages(mock_client, unread_only=True)
        params = mock_client.get.call_args[1].get("params", {})
        assert params.get("unread_only") is True

    def test_reply_to_message(self, mock_client) -> None:
        mock_client.post.return_value = {"id": 99}
        from reverb_mcp.tools.shop import reply_to_message

        result = reply_to_message(mock_client, conversation_id=1, body="Thanks!")
        assert result["success"] is True
        assert result["data"]["conversation_id"] == 1
        assert result["data"]["sent"] is True

    def test_reply_missing_body(self, mock_client) -> None:
        from reverb_mcp.tools.shop import reply_to_message

        result = reply_to_message(mock_client, conversation_id=1, body="")
        assert result["success"] is False

    def test_mark_message_read(self, mock_client) -> None:
        mock_client.put.return_value = {}
        from reverb_mcp.tools.shop import mark_message_read

        result = mark_message_read(mock_client, conversation_id=1)
        assert result["success"] is True
        assert result["data"]["conversation_id"] == 1
        assert result["data"]["read"] is True
        payload = mock_client.put.call_args[1]["json_body"]
        assert payload["read"] is True


class TestFeedback:
    def test_get_feedback_received(self, mock_client) -> None:
        mock_client.get.return_value = {"feedbacks": [{"id": 1}], "_links": {}}
        from reverb_mcp.tools.shop import get_feedback_received

        result = get_feedback_received(mock_client)
        assert result["success"] is True
        assert len(result["data"]["feedbacks"]) == 1

    def test_get_feedback_sent(self, mock_client) -> None:
        mock_client.get.return_value = {"feedbacks": [{"id": 2}], "_links": {}}
        from reverb_mcp.tools.shop import get_feedback_sent

        result = get_feedback_sent(mock_client)
        assert result["success"] is True
        assert len(result["data"]["feedbacks"]) == 1

    def test_leave_feedback(self, mock_client) -> None:
        mock_client.post.return_value = {"id": 5}
        from reverb_mcp.tools.shop import leave_feedback

        result = leave_feedback(mock_client, order_id="123", rating=5, message="Great buyer!")
        assert result["success"] is True
        assert result["data"]["order_id"] == "123"
        assert result["data"]["rating"] == 5
        assert result["data"]["submitted"] is True

    def test_leave_feedback_invalid_rating(self, mock_client) -> None:
        from reverb_mcp.tools.shop import leave_feedback

        result = leave_feedback(mock_client, order_id="123", rating=6, message="test")
        assert result["success"] is False

    def test_leave_feedback_missing_message(self, mock_client) -> None:
        from reverb_mcp.tools.shop import leave_feedback

        result = leave_feedback(mock_client, order_id="123", rating=5, message="")
        assert result["success"] is False

    def test_leave_feedback_api_error(self, mock_client) -> None:
        mock_client.post.side_effect = ReverbAPIError("Error")
        from reverb_mcp.tools.shop import leave_feedback

        result = leave_feedback(mock_client, order_id="123", rating=5, message="Great!")
        assert result["success"] is False

    def test_get_feedback_received_api_error(self, mock_client) -> None:
        mock_client.get.side_effect = ReverbAPIError("Error")
        from reverb_mcp.tools.shop import get_feedback_received

        result = get_feedback_received(mock_client)
        assert result["success"] is False

    def test_get_feedback_sent_api_error(self, mock_client) -> None:
        mock_client.get.side_effect = ReverbAPIError("Error")
        from reverb_mcp.tools.shop import get_feedback_sent

        result = get_feedback_sent(mock_client)
        assert result["success"] is False


class TestVacationModeErrors:
    def test_enable_api_error(self, mock_client) -> None:
        mock_client.post.side_effect = ReverbAPIError("Error")
        from reverb_mcp.tools.shop import enable_vacation_mode

        result = enable_vacation_mode(mock_client)
        assert result["success"] is False

    def test_disable_api_error(self, mock_client) -> None:
        mock_client.delete.side_effect = ReverbAPIError("Error")
        from reverb_mcp.tools.shop import disable_vacation_mode

        result = disable_vacation_mode(mock_client)
        assert result["success"] is False

    def test_get_status_api_error(self, mock_client) -> None:
        mock_client.get.side_effect = ReverbAPIError("Error")
        from reverb_mcp.tools.shop import get_vacation_status

        result = get_vacation_status(mock_client)
        assert result["success"] is False


class TestMessageErrors:
    def test_get_messages_api_error(self, mock_client) -> None:
        mock_client.get.side_effect = ReverbAPIError("Error")
        from reverb_mcp.tools.shop import get_messages

        result = get_messages(mock_client)
        assert result["success"] is False

    def test_reply_api_error(self, mock_client) -> None:
        mock_client.post.side_effect = ReverbAPIError("Error")
        from reverb_mcp.tools.shop import reply_to_message

        result = reply_to_message(mock_client, conversation_id=1, body="Hi")
        assert result["success"] is False

    def test_mark_read_api_error(self, mock_client) -> None:
        mock_client.put.side_effect = ReverbAPIError("Error")
        from reverb_mcp.tools.shop import mark_message_read

        result = mark_message_read(mock_client, conversation_id=1)
        assert result["success"] is False
