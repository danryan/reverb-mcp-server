from __future__ import annotations

from unittest.mock import MagicMock

from reverb_mcp.utils.errors import ErrorInfo, ToolResult, normalize_error, success_result


class TestSuccessResult:
    """Tests for success_result helper."""

    def test_returns_success_tool_result(self) -> None:
        data = {"id": 123, "title": "Test"}
        result = success_result(data)
        assert result["success"] is True
        assert result["data"] == data
        assert result["error"] is None


class TestNormalizeError:
    """Tests for normalize_error."""

    def _mock_response(self, status_code: int, json_body: dict[str, object] | None = None) -> MagicMock:
        resp = MagicMock()
        resp.status_code = status_code
        if json_body is not None:
            resp.json.return_value = json_body
        else:
            resp.json.side_effect = ValueError("No JSON")
        return resp

    def test_401_auth_error(self) -> None:
        resp = self._mock_response(401)
        result = normalize_error(resp)
        assert result["success"] is False
        assert result["error"] is not None
        assert result["error"]["code"] == "auth_error"

    def test_404_not_found(self) -> None:
        resp = self._mock_response(404)
        result = normalize_error(resp)
        assert result["success"] is False
        assert result["error"] is not None
        assert result["error"]["code"] == "not_found"

    def test_422_validation_error(self) -> None:
        body = {"errors": {"price": ["must be greater than 0"]}}
        resp = self._mock_response(422, body)
        result = normalize_error(resp)
        assert result["success"] is False
        assert result["error"] is not None
        assert result["error"]["code"] == "validation_error"
        assert "price" in result["error"].get("details", "")

    def test_429_rate_limited(self) -> None:
        resp = self._mock_response(429)
        result = normalize_error(resp)
        assert result["success"] is False
        assert result["error"] is not None
        assert result["error"]["code"] == "rate_limited"

    def test_500_server_error(self) -> None:
        resp = self._mock_response(500)
        result = normalize_error(resp)
        assert result["success"] is False
        assert result["error"] is not None
        assert result["error"]["code"] == "server_error"

    def test_503_server_error(self) -> None:
        resp = self._mock_response(503)
        result = normalize_error(resp)
        assert result["success"] is False
        assert result["error"] is not None
        assert result["error"]["code"] == "server_error"


class TestToolResultTypes:
    """Verify TypedDict shapes."""

    def test_error_info_shape(self) -> None:
        info: ErrorInfo = {"code": "test", "message": "msg"}
        assert info["code"] == "test"

    def test_tool_result_shape(self) -> None:
        result: ToolResult = {"success": True, "data": {}, "error": None}
        assert result["success"] is True
