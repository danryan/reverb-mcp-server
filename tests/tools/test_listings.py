from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from reverb_mcp.exceptions import ReverbValidationError

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


def _load_fixture(name: str) -> dict[str, Any]:
    with (FIXTURES_DIR / name).open() as f:
        return json.load(f)


@pytest.fixture
def mock_client():
    return MagicMock()


@pytest.fixture
def listing_data():
    return _load_fixture("listing.json")


class TestCreateListing:
    """Tests for create_listing tool."""

    def test_success(self, mock_client) -> None:
        mock_client.post.return_value = {"id": 12345, "state": {"slug": "draft"}}

        from reverb_mcp.tools.listings import create_listing

        result = create_listing(
            mock_client,
            make="Roland",
            model="Juno-106",
            condition_uuid="df268ad1-c462-4ba6-b6db-e007e23922ea",
            price_amount="1299.00",
            price_currency="USD",
        )

        assert result["success"] is True
        assert result["data"]["id"] == 12345

    def test_missing_required_param(self, mock_client) -> None:
        from reverb_mcp.tools.listings import create_listing

        result = create_listing(
            mock_client,
            make="Roland",
            model="",
            condition_uuid="abc",
            price_amount="100",
            price_currency="USD",
        )
        assert result["success"] is False
        assert "model" in result["error"]["message"].lower()

    def test_api_error(self, mock_client) -> None:
        mock_client.post.side_effect = ReverbValidationError("Validation failed")

        from reverb_mcp.tools.listings import create_listing

        result = create_listing(
            mock_client,
            make="Roland",
            model="Juno-106",
            condition_uuid="abc",
            price_amount="100",
            price_currency="USD",
        )
        assert result["success"] is False

    def test_payload_structure(self, mock_client) -> None:
        """Verify price/condition/category wrapping per AGENTS.md spec."""
        mock_client.post.return_value = {"id": 1}

        from reverb_mcp.tools.listings import create_listing

        create_listing(
            mock_client,
            make="Roland",
            model="Juno-106",
            condition_uuid="abc-uuid",
            price_amount="1299.00",
            price_currency="USD",
            category_uuids=["cat-uuid-1"],
            description="Test description",
        )

        payload = mock_client.post.call_args[1]["json_body"]
        assert payload["price"] == {"amount": "1299.00", "currency": "USD"}
        assert payload["condition"] == {"uuid": "abc-uuid"}
        assert payload["categories"] == [{"uuid": "cat-uuid-1"}]


class TestUpdateListing:
    """Tests for update_listing tool."""

    def test_success(self, mock_client, listing_data) -> None:
        mock_client.put.return_value = listing_data

        from reverb_mcp.tools.listings import update_listing

        result = update_listing(
            mock_client,
            listing_id=12345,
            price_amount="1399.00",
            price_currency="USD",
        )
        assert result["success"] is True

    def test_missing_listing_id(self, mock_client) -> None:
        from reverb_mcp.tools.listings import update_listing

        result = update_listing(mock_client, listing_id=0)
        assert result["success"] is False


class TestPublishListing:
    """Tests for publish_listing tool."""

    def test_success(self, mock_client, listing_data) -> None:
        mock_client.put.return_value = listing_data

        from reverb_mcp.tools.listings import publish_listing

        result = publish_listing(mock_client, listing_id=12345)
        assert result["success"] is True
        payload = mock_client.put.call_args[1]["json_body"]
        assert payload["publish"] == "true"

    def test_missing_listing_id(self, mock_client) -> None:
        from reverb_mcp.tools.listings import publish_listing

        result = publish_listing(mock_client, listing_id=0)
        assert result["success"] is False


class TestEndListing:
    """Tests for end_listing tool."""

    def test_success(self, mock_client) -> None:
        mock_client.put.return_value = {"id": 12345}

        from reverb_mcp.tools.listings import end_listing

        result = end_listing(mock_client, listing_id=12345, reason="not_sold")
        assert result["success"] is True

    def test_invalid_reason(self, mock_client) -> None:
        from reverb_mcp.tools.listings import end_listing

        result = end_listing(mock_client, listing_id=12345, reason="invalid")
        assert result["success"] is False


class TestGetListing:
    """Tests for get_listing tool."""

    def test_success(self, mock_client, listing_data) -> None:
        mock_client.get.return_value = listing_data

        from reverb_mcp.tools.listings import get_listing

        result = get_listing(mock_client, listing_id=12345)
        assert result["success"] is True
        assert result["data"]["id"] == 12345

    def test_missing_listing_id(self, mock_client) -> None:
        from reverb_mcp.tools.listings import get_listing

        result = get_listing(mock_client, listing_id=0)
        assert result["success"] is False


class TestFindMyListings:
    """Tests for find_my_listings tool."""

    @pytest.fixture(autouse=True)
    def clear_listings_cache(self) -> None:
        """Clear the listings module cache between tests."""
        from reverb_mcp.tools import listings

        listings._cache._store.clear()

    def test_success(self, mock_client: MagicMock) -> None:
        mock_client.get.return_value = {"listings": [], "total": 0, "_links": {}}

        from reverb_mcp.tools.listings import find_my_listings

        result = find_my_listings(mock_client)
        assert result["success"] is True

    def test_defaults_to_state_all(self, mock_client: MagicMock) -> None:
        mock_client.get.return_value = {"listings": [], "total": 0, "_links": {}}

        from reverb_mcp.tools.listings import find_my_listings

        find_my_listings(mock_client)
        params = mock_client.get.call_args[1].get("params", {})
        assert params.get("state") == "all"

    def test_no_page_param(self) -> None:
        """find_my_listings no longer accepts a page param - uses paginate_all."""
        import inspect

        from reverb_mcp.tools.listings import find_my_listings

        sig = inspect.signature(find_my_listings)
        assert "page" not in sig.parameters

    def test_second_call_uses_cache(self, mock_client: MagicMock) -> None:
        mock_client.get.return_value = {"listings": [], "total": 0, "_links": {}}

        from reverb_mcp.tools.listings import find_my_listings

        find_my_listings(mock_client)
        find_my_listings(mock_client)
        mock_client.get.assert_called_once()

    def test_force_refresh_bypasses_cache(self, mock_client: MagicMock) -> None:
        mock_client.get.return_value = {"listings": [], "total": 0, "_links": {}}

        from reverb_mcp.tools.listings import find_my_listings

        find_my_listings(mock_client)
        find_my_listings(mock_client, force_refresh=True)
        assert mock_client.get.call_count == 2


class TestDeleteDraft:
    """Tests for delete_draft tool."""

    def test_success(self, mock_client) -> None:
        mock_client.delete.return_value = {}

        from reverb_mcp.tools.listings import delete_draft

        result = delete_draft(mock_client, listing_id=12345)
        assert result["success"] is True
        mock_client.delete.assert_called_once_with(f"/listings/{12345}")

    def test_missing_listing_id(self, mock_client) -> None:
        from reverb_mcp.tools.listings import delete_draft

        result = delete_draft(mock_client, listing_id=0)
        assert result["success"] is False


class TestBumpListing:
    """Tests for bump_listing tool."""

    def test_success(self, mock_client) -> None:
        mock_client.post.return_value = {}

        from reverb_mcp.tools.listings import bump_listing

        result = bump_listing(mock_client, listing_id=12345)
        assert result["success"] is True


class TestDeleteListingImage:
    """Tests for delete_listing_image tool."""

    def test_success(self, mock_client) -> None:
        mock_client.delete.return_value = {}

        from reverb_mcp.tools.listings import delete_listing_image

        result = delete_listing_image(mock_client, listing_id=12345, image_id=99)
        assert result["success"] is True
        mock_client.delete.assert_called_once_with(f"/listings/{12345}/images/{99}")

    def test_missing_params(self, mock_client) -> None:
        from reverb_mcp.tools.listings import delete_listing_image

        result = delete_listing_image(mock_client, listing_id=0, image_id=99)
        assert result["success"] is False
