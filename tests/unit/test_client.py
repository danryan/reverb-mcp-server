from __future__ import annotations

import os
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from reverb_mcp.exceptions import (
    ReverbAPIError,
    ReverbAuthError,
    ReverbRateLimitError,
    ReverbValidationError,
)


def _make_response(status_code: int = 200, json_data: dict[str, Any] | None = None) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    resp.ok = 200 <= status_code < 300
    return resp


@pytest.fixture(autouse=True)
def _unit_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Allow standalone client tests to import settings without a real credential."""
    if "REVERB_API_TOKEN" not in os.environ:
        monkeypatch.setenv("REVERB_API_TOKEN", "unit-test-only")
        monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")


@pytest.fixture
def client():
    """Patch only the settings this mock needs and restore them on teardown."""
    from reverb_mcp import config
    from reverb_mcp.client import ReverbClient

    with (
        patch.object(config, "REVERB_API_TOKEN", "test-tok"),
        patch.object(config, "BASE_URL", "https://api.reverb.com/api"),
        patch("reverb_mcp.client.requests.Session") as session,
    ):
        yield ReverbClient(), session.return_value


class TestReverbClientInit:
    """Test client initialization."""

    def test_sets_default_headers(self, client) -> None:
        _, session = client
        headers = session.headers.update.call_args[0][0]
        assert headers["Authorization"] == "Bearer test-tok"
        assert headers["Content-Type"] == "application/hal+json"
        assert headers["Accept"] == "application/hal+json"
        assert headers["Accept-Version"] == "3.0"

    def test_stores_base_url(self, client) -> None:
        c, _ = client
        assert c.base_url == "https://api.reverb.com/api"


class TestReverbClientGet:
    """Test GET requests."""

    def test_get_success(self, client) -> None:
        c, _ = client
        resp = _make_response(200, {"id": 123})
        with patch("reverb_mcp.client.retry_with_backoff", return_value=resp):
            result = c.get("/listings/123")
        assert result == {"id": 123}

    def test_get_with_params(self, client) -> None:
        c, _ = client
        resp = _make_response(200, {"listings": []})
        with patch("reverb_mcp.client.retry_with_backoff", return_value=resp):
            result = c.get("/listings", params={"query": "juno"})
        assert result == {"listings": []}


def test_timeout_is_normalized(client: tuple[Any, Any]) -> None:
    import requests

    c, session = client
    session.request.side_effect = requests.Timeout("network timeout")
    with pytest.raises(ReverbAPIError):
        c.get("/shop")
    assert session.request.call_args.kwargs["timeout"] == (5, 30)
    session.request.assert_called_once()


class TestReverbClientErrors:
    """Test error handling."""

    def test_401_raises_auth_error(self, client) -> None:
        c, _ = client
        resp = _make_response(401)
        with (
            patch("reverb_mcp.client.retry_with_backoff", return_value=resp),
            pytest.raises(ReverbAuthError),
        ):
            c.get("/shop")

    def test_422_raises_validation_error(self, client) -> None:
        c, _ = client
        resp = _make_response(422, {"errors": {"price": ["too low"]}})
        with (
            patch("reverb_mcp.client.retry_with_backoff", return_value=resp),
            pytest.raises(ReverbValidationError),
        ):
            c.post("/listings", json_body={"price": {"amount": "-1"}})

    def test_429_raises_rate_limit_error(self, client) -> None:
        c, _ = client
        resp = _make_response(429)
        with (
            patch("reverb_mcp.client.retry_with_backoff", return_value=resp),
            pytest.raises(ReverbRateLimitError),
        ):
            c.get("/listings")

    def test_500_raises_api_error(self, client) -> None:
        c, _ = client
        resp = _make_response(500)
        with (
            patch("reverb_mcp.client.retry_with_backoff", return_value=resp),
            pytest.raises(ReverbAPIError),
        ):
            c.get("/listings")


@pytest.mark.parametrize("status", [200, 204])
def test_empty_write_success(client: tuple[Any, Any], status: int) -> None:
    c, session = client
    session.request.return_value = _make_response(status)
    session.request.return_value.content = b""
    session.request.return_value.json.side_effect = ValueError("empty")
    assert c.put("/bump/v2/bids", json_body={"products": [42], "bid": 0.035}) == {}
    session.request.return_value.json.assert_not_called()


class TestReverbClientMethods:
    """Test POST, PUT, DELETE methods."""

    def test_post(self, client) -> None:
        c, _ = client
        resp = _make_response(201, {"id": 999})
        with patch("reverb_mcp.client.retry_with_backoff", return_value=resp):
            result = c.post("/listings", json_body={"title": "Test"})
        assert result == {"id": 999}

    def test_put(self, client) -> None:
        c, _ = client
        resp = _make_response(200, {"id": 123, "title": "Updated"})
        with patch("reverb_mcp.client.retry_with_backoff", return_value=resp):
            result = c.put("/listings/123", json_body={"title": "Updated"})
        assert result == {"id": 123, "title": "Updated"}

    def test_delete(self, client) -> None:
        c, _ = client
        resp = _make_response(200, {})
        with patch("reverb_mcp.client.retry_with_backoff", return_value=resp):
            result = c.delete("/listings/123")
        assert result == {}


class TestReverbClientURLResolution:
    """Test URL resolution logic."""

    def test_relative_path(self, client) -> None:
        c, _ = client
        resp = _make_response(200, {})
        with patch("reverb_mcp.client.retry_with_backoff", return_value=resp):
            c.get("/listings/123")

    def test_full_url_passthrough(self, client) -> None:
        c, _ = client
        resp = _make_response(200, {})
        with patch("reverb_mcp.client.retry_with_backoff", return_value=resp):
            c.get("https://api.reverb.com/api/listings/123")

    def test_hal_link_with_api_prefix(self, client) -> None:
        c, _ = client
        resp = _make_response(200, {})
        with patch("reverb_mcp.client.retry_with_backoff", return_value=resp):
            c.get("/api/listings?page=2")


def test_integration_guard_rejects_production() -> None:
    from reverb_mcp import config
    from tests.integration import conftest

    with (
        patch.dict("os.environ", REVERB_ENV="production", REVERB_API_TOKEN="mock"),
        patch.object(config, "BASE_URL", "https://api.reverb.com/api"),
        pytest.raises(pytest.skip.Exception),
    ):
        conftest.require_sandbox_token.__wrapped__()


def test_integration_guard_rejects_mismatched_url() -> None:
    from reverb_mcp import config
    from tests.integration import conftest

    with (
        patch.dict("os.environ", REVERB_ENV="sandbox", REVERB_API_TOKEN="mock"),
        patch.object(config, "BASE_URL", "https://api.reverb.com/api"),
        pytest.raises(pytest.skip.Exception),
    ):
        conftest.require_sandbox_token.__wrapped__()


@pytest.mark.parametrize(
    "path",
    ["https://sandbox.reverb.com/api/listings", "http://api.reverb.com/api/listings", "//example.com/api/listings"],
)
def test_reject_foreign_links(client: tuple[Any, Any], path: str) -> None:
    c, session = client
    with pytest.raises(ReverbAPIError):
        c.get(path)
    session.request.assert_not_called()


def test_no_automatic_redirects(client: tuple[Any, Any]) -> None:
    c, session = client
    session.request.return_value = _make_response(302)
    with pytest.raises(ReverbAPIError):
        c.get("/listings")
    assert session.request.call_args.kwargs["allow_redirects"] is False


def test_mock_client_restores_sandbox_settings() -> None:
    from reverb_mcp import config

    with patch.dict(config.__dict__, BASE_URL="https://sandbox.reverb.com/api", REVERB_API_TOKEN="sandbox-test"):
        fixture = client.__wrapped__()
        next(fixture)
        fixture.close()
        assert config.BASE_URL == "https://sandbox.reverb.com/api"
        assert config.REVERB_API_TOKEN == "sandbox-test"


@pytest.mark.parametrize("fixture_name", ["mcp_client", "known_listing_id"])
def test_integration_client_rechecks_destination(fixture_name: str) -> None:
    from reverb_mcp import config
    from tests.integration import conftest

    with (
        patch.dict("os.environ", REVERB_ENV="sandbox", REVERB_API_TOKEN="mock"),
        patch.object(config, "BASE_URL", "https://sandbox.reverb.com/api"),
        patch.object(config, "REVERB_ENV", "sandbox"),
        patch.object(config, "REVERB_API_TOKEN", "mock"),
        patch("requests.Session.request") as request,
        patch.object(conftest.server_module, "_client", None),
    ):
        conftest.require_sandbox_token.__wrapped__()
        config.BASE_URL = "https://api.reverb.com/api"
        with pytest.raises(pytest.skip.Exception):
            next(getattr(conftest, fixture_name).__wrapped__())
        request.assert_not_called()


@pytest.mark.parametrize("delete_status", [200, 500])
def test_nested_draft_cleanup_on_fixture_close(delete_status: int) -> None:
    from tests.integration import conftest

    with (
        patch.dict("os.environ", REVERB_ENV="sandbox", REVERB_API_TOKEN="mock"),
        patch.object(conftest.config, "BASE_URL", "https://sandbox.reverb.com/api"),
        patch.object(conftest.config, "REVERB_ENV", "sandbox"),
        patch.object(conftest.config, "REVERB_API_TOKEN", "mock"),
        patch("requests.Session.request") as request,
    ):
        request.side_effect = [_make_response(201, {"listing": {"id": 42}}), _make_response(delete_status)]
        fixture = conftest.known_listing_id.__wrapped__()
        assert next(fixture) == "42"
        if delete_status == 500:
            with pytest.raises(pytest.fail.Exception, match="42"):
                fixture.close()
        else:
            fixture.close()
        assert request.call_count == 2
        assert request.call_args.args[:2] == ("DELETE", "https://sandbox.reverb.com/api/listings/42")
