from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

from reverb_mcp.exceptions import ReverbValidationError

if TYPE_CHECKING:
    from unittest.mock import MagicMock


@pytest.mark.parametrize("operation", ["create", "update"])
def test_write_envelope(mock_client: MagicMock, listing_response: dict[str, Any], operation: str) -> None:
    from reverb_mcp.tools.listings import create_listing, update_listing

    envelope = {"listing": listing_response, "warnings": ["review"], "errors": []}
    mock_client.post.return_value = mock_client.put.return_value = envelope
    if operation == "create":
        result = create_listing(
            mock_client, make="Test", model="Smoke", condition_uuid="abc", price_amount="100", price_currency="USD"
        )
    else:
        result = update_listing(mock_client, listing_id=12345, model="Smoke")
    assert result["data"]["id"] == listing_response["id"]
    assert result["data"]["warnings"] == ["review"]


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

    def test_success(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        mock_client.put.return_value = listing_response

        from reverb_mcp.tools.listings import update_listing

        result = update_listing(
            mock_client,
            listing_id=12345,
            price_amount="1399.00",
            price_currency="USD",
        )
        assert result["success"] is True
        assert result["data"]["id"] == 12345
        assert result["data"]["title"] == "Roland Juno-106 Analog Synthesizer 1984"

    def test_missing_listing_id(self, mock_client) -> None:
        from reverb_mcp.tools.listings import update_listing

        result = update_listing(mock_client, listing_id=0)
        assert result["success"] is False

    def test_api_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbMCPError
        from reverb_mcp.tools.listings import update_listing

        mock_client.put.side_effect = ReverbMCPError("Error")
        result = update_listing(mock_client, listing_id=12345, price_amount="999.00", price_currency="USD")
        assert result["success"] is False


class TestPublishListing:
    """Tests for publish_listing tool."""

    def test_success(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        mock_client.put.return_value = listing_response

        from reverb_mcp.tools.listings import publish_listing

        result = publish_listing(mock_client, listing_id=12345)
        assert result["success"] is True
        assert result["data"]["listing_id"] == 12345
        assert result["data"]["published"] is True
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
        assert result["data"]["listing_id"] == 12345
        assert result["data"]["ended"] is True

    def test_invalid_reason(self, mock_client) -> None:
        from reverb_mcp.tools.listings import end_listing

        result = end_listing(mock_client, listing_id=12345, reason="invalid")
        assert result["success"] is False


class TestGetListing:
    """Tests for get_listing tool."""

    def test_success(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        mock_client.get.return_value = listing_response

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

    def test_success(self, mock_client: MagicMock, my_listings_response: dict[str, Any]) -> None:
        mock_client.get.return_value = my_listings_response

        from reverb_mcp.tools.listings import find_my_listings

        result = find_my_listings(mock_client)
        assert result["success"] is True
        assert result["data"]["total"] == 1
        assert result["data"]["listings"][0]["id"] == 11111

    def test_defaults_to_state_all(self, mock_client: MagicMock, my_listings_response: dict[str, Any]) -> None:
        mock_client.get.return_value = my_listings_response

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

    def test_second_call_uses_cache(self, mock_client: MagicMock, my_listings_response: dict[str, Any]) -> None:
        mock_client.get.return_value = my_listings_response

        from reverb_mcp.tools.listings import find_my_listings

        find_my_listings(mock_client)
        find_my_listings(mock_client)
        mock_client.get.assert_called_once()

    def test_force_refresh_bypasses_cache(self, mock_client: MagicMock, my_listings_response: dict[str, Any]) -> None:
        mock_client.get.return_value = my_listings_response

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
        assert result["data"]["listing_id"] == 12345
        assert result["data"]["bumped"] is True

    def test_missing_listing_id(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import bump_listing

        result = bump_listing(mock_client, listing_id=0)
        assert result["success"] is False
        assert "listing_id" in result["error"]["message"].lower()

    def test_api_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbMCPError
        from reverb_mcp.tools.listings import bump_listing

        mock_client.post.side_effect = ReverbMCPError("Error")
        result = bump_listing(mock_client, listing_id=12345)
        assert result["success"] is False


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


class TestUpdateListingImages:
    """Tests for update_listing_images tool."""

    def test_success(self, mock_client: MagicMock) -> None:
        mock_client.put.return_value = {"id": 12345}

        from reverb_mcp.tools.listings import update_listing_images

        result = update_listing_images(
            mock_client,
            listing_id=12345,
            photos=["https://example.com/img1.jpg", "https://example.com/img2.jpg"],
        )
        assert result["success"] is True
        assert result["data"]["listing_id"] == 12345
        assert result["data"]["updated"] is True
        payload = mock_client.put.call_args[1]["json_body"]
        assert payload["photos"] == ["https://example.com/img1.jpg", "https://example.com/img2.jpg"]

    def test_override_position_in_payload(self, mock_client: MagicMock) -> None:
        mock_client.put.return_value = {"id": 12345}

        from reverb_mcp.tools.listings import update_listing_images

        update_listing_images(
            mock_client,
            listing_id=12345,
            photos=["https://example.com/img1.jpg"],
            photo_upload_method="override_position",
        )
        payload = mock_client.put.call_args[1]["json_body"]
        assert payload["photo_upload_method"] == "override_position"

    def test_missing_listing_id(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import update_listing_images

        result = update_listing_images(
            mock_client,
            listing_id=0,
            photos=["https://example.com/img1.jpg"],
        )
        assert result["success"] is False
        assert "listing_id" in result["error"]["message"].lower()

    def test_empty_photos(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import update_listing_images

        result = update_listing_images(mock_client, listing_id=12345, photos=[])
        assert result["success"] is False
        assert "photos" in result["error"]["message"].lower()

    def test_api_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbMCPError
        from reverb_mcp.tools.listings import update_listing_images

        mock_client.put.side_effect = ReverbMCPError("Error")
        result = update_listing_images(
            mock_client,
            listing_id=12345,
            photos=["https://example.com/img1.jpg"],
        )
        assert result["success"] is False


class TestCreateSale:
    """Tests for create_sale tool."""

    def test_success_with_percentage(self, mock_client: MagicMock) -> None:
        mock_client.post.return_value = {"id": 99}

        from reverb_mcp.tools.listings import create_sale

        result = create_sale(mock_client, listing_id=12345, percentage=10)
        assert result["success"] is True
        assert result["data"]["listing_id"] == 12345
        assert result["data"]["created"] is True
        payload = mock_client.post.call_args[1]["json_body"]
        assert payload["percentage"] == 10

    def test_success_with_sale_price(self, mock_client: MagicMock) -> None:
        mock_client.post.return_value = {"id": 99}

        from reverb_mcp.tools.listings import create_sale

        result = create_sale(mock_client, listing_id=12345, sale_price="999.00")
        assert result["success"] is True
        assert result["data"]["listing_id"] == 12345
        assert result["data"]["created"] is True
        payload = mock_client.post.call_args[1]["json_body"]
        assert payload["sale_price"] == "999.00"

    def test_missing_listing_id(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import create_sale

        result = create_sale(mock_client, listing_id=0)
        assert result["success"] is False
        assert "listing_id" in result["error"]["message"].lower()

    def test_api_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbMCPError
        from reverb_mcp.tools.listings import create_sale

        mock_client.post.side_effect = ReverbMCPError("Error")
        result = create_sale(mock_client, listing_id=12345, percentage=10)
        assert result["success"] is False


class TestSendDirectOffer:
    """Tests for send_direct_offer tool."""

    def test_success(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        offer_url = "https://api.reverb.com/api/my/offers/direct"
        listing_with_links = {**listing_response, "_links": {"make_offer": {"href": offer_url}}}
        mock_client.get.return_value = listing_with_links
        mock_client.post.return_value = {"id": 999, "status": "pending"}

        from reverb_mcp.tools.listings import send_direct_offer

        result = send_direct_offer(
            mock_client,
            listing_id=12345,
            price_amount="1200.00",
            price_currency="USD",
        )
        assert result["success"] is True
        assert result["data"]["listing_id"] == 12345
        assert result["data"]["price_amount"] == "1200.00"
        assert result["data"]["offered"] is True
        mock_client.get.assert_called_once_with("/listings/12345")
        payload = mock_client.post.call_args[1]["json_body"]
        assert payload["price"] == {"amount": "1200.00", "currency": "USD"}

    def test_with_shipping(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        offer_url = "https://api.reverb.com/api/my/offers/direct"
        listing_with_links = {**listing_response, "_links": {"make_offer": {"href": offer_url}}}
        mock_client.get.return_value = listing_with_links
        mock_client.post.return_value = {"id": 999}

        from reverb_mcp.tools.listings import send_direct_offer

        result = send_direct_offer(
            mock_client,
            listing_id=12345,
            price_amount="1200.00",
            price_currency="USD",
            shipping_amount="15.00",
        )
        assert result["success"] is True
        assert result["data"]["offered"] is True
        payload = mock_client.post.call_args[1]["json_body"]
        assert payload["shipping_price"] == {"amount": "15.00", "currency": "USD"}

    def test_missing_listing_id(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import send_direct_offer

        result = send_direct_offer(mock_client, listing_id=0, price_amount="100.00", price_currency="USD")
        assert result["success"] is False
        assert "listing_id" in result["error"]["message"].lower()

    def test_missing_price(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import send_direct_offer

        result = send_direct_offer(mock_client, listing_id=12345, price_amount="", price_currency="USD")
        assert result["success"] is False
        assert "price_amount" in result["error"]["message"].lower()

    def test_missing_currency(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import send_direct_offer

        result = send_direct_offer(mock_client, listing_id=12345, price_amount="100.00", price_currency="")
        assert result["success"] is False
        assert "price_currency" in result["error"]["message"].lower()

    def test_no_make_offer_link(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        mock_client.get.return_value = {**listing_response, "_links": {}}

        from reverb_mcp.tools.listings import send_direct_offer

        result = send_direct_offer(mock_client, listing_id=12345, price_amount="100.00", price_currency="USD")
        assert result["success"] is False
        assert "make_offer" in result["error"]["message"].lower()

    def test_api_error_on_get(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbMCPError
        from reverb_mcp.tools.listings import send_direct_offer

        mock_client.get.side_effect = ReverbMCPError("Error")
        result = send_direct_offer(mock_client, listing_id=12345, price_amount="100.00", price_currency="USD")
        assert result["success"] is False

    def test_api_error_on_post(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        from reverb_mcp.exceptions import ReverbMCPError
        from reverb_mcp.tools.listings import send_direct_offer

        offer_url = "https://api.reverb.com/api/my/offers/direct"
        mock_client.get.return_value = {**listing_response, "_links": {"make_offer": {"href": offer_url}}}
        mock_client.post.side_effect = ReverbMCPError("Error")
        result = send_direct_offer(mock_client, listing_id=12345, price_amount="100.00", price_currency="USD")
        assert result["success"] is False


@pytest.mark.parametrize("operation", ["create", "update"])
@pytest.mark.parametrize("status", [200, 204])
def test_empty_listing_write_is_unconfirmed(operation: str, status: int, mocker: Any) -> None:
    from requests import Response

    from reverb_mcp.client import ReverbClient
    from reverb_mcp.tools.listings import create_listing, update_listing

    response = Response()
    response.status_code = status
    request = mocker.patch("requests.Session.request", return_value=response)
    client = ReverbClient()
    if operation == "create":
        result = create_listing(
            client, make="Test", model="Smoke", condition_uuid="abc", price_amount="100", price_currency="USD"
        )
    else:
        result = update_listing(client, listing_id=42, model="Smoke")
    request.assert_called_once()
    assert result["success"] is False
    assert "listing ID" in result["error"]["message"]
    assert "before retrying" in result["error"]["message"]
