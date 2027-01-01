from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from reverb_mcp import config
from reverb_mcp.exceptions import ReverbMCPError
from reverb_mcp.utils import slim_listing
from reverb_mcp.utils.cache import TTLCache, make_cached
from reverb_mcp.utils.errors import ToolResult, error_result, success_result
from reverb_mcp.utils.pagination import paginate_all

if TYPE_CHECKING:
    from reverb_mcp.client import ReverbClient

logger = logging.getLogger(__name__)

_VALID_END_REASONS = {"not_sold", "reverb_sale"}
_DEFAULT_PER_PAGE = 50
_LISTING_FIELDS: frozenset[str] = frozenset(
    {
        "id",
        "title",
        "make",
        "model",
        "condition",
        "price",
        "inventory",
        "state",
        "created_at",
        "published_at",
        "slug",
        "sku",
    }
)

_cache = TTLCache()
_cached = make_cached(_cache, ttl_seconds=config.MY_LISTINGS_CACHE_TTL_MINUTES * 60)


def create_listing(  # noqa: PLR0913  # many optional listing fields required by the Reverb API schema
    client: ReverbClient,
    *,
    make: str,
    model: str,
    condition_uuid: str,
    price_amount: str,
    price_currency: str,
    category_uuids: list[str] | None = None,
    description: str | None = None,
    photos: list[str] | None = None,
    shipping_profile_id: int | None = None,
    sku: str | None = None,
    year: str | None = None,
    finish: str | None = None,
    offers_enabled: bool | None = None,
    has_inventory: bool | None = None,
    inventory: int | None = None,
    videos: list[str] | None = None,
    upc: str | None = None,
    upc_does_not_apply: bool | None = None,
) -> ToolResult:
    """Create a new Reverb listing."""
    for field_name, value in [
        ("make", make),
        ("model", model),
        ("condition_uuid", condition_uuid),
        ("price_amount", price_amount),
        ("price_currency", price_currency),
    ]:
        if not value:
            return error_result("validation_error", f"{field_name} is required.")

    payload = _build_listing_payload(
        make=make,
        model=model,
        condition_uuid=condition_uuid,
        price_amount=price_amount,
        price_currency=price_currency,
        category_uuids=category_uuids,
        description=description,
        photos=photos,
        shipping_profile_id=shipping_profile_id,
        sku=sku,
        year=year,
        finish=finish,
        offers_enabled=offers_enabled,
        has_inventory=has_inventory,
        inventory=inventory,
        videos=videos,
        upc=upc,
        upc_does_not_apply=upc_does_not_apply,
    )

    try:
        response = client.post("/listings", json_body=payload)
    except ReverbMCPError as exc:
        logger.exception("create_listing failed")
        return error_result("api_error", str(exc))

    return _write_result(response)


def _write_result(response: dict[str, Any]) -> ToolResult:
    """Reverb wraps writes in a listing envelope. Older responses may be flat."""
    listing = response.get("listing", response)
    if not isinstance(listing, dict) or not listing.get("id"):
        return error_result("api_error", "Reverb returned no listing ID. Check your listings before retrying.")
    data = {k: listing[k] for k in ("id", "title", "state", "price", "slug") if k in listing}
    data["_links"] = listing.get("_links", response.get("_links", {}))
    if response.get("warnings"):
        data["warnings"] = response["warnings"]
    return success_result(data)


def update_listing(
    client: ReverbClient,
    *,
    listing_id: int,
    **kwargs: Any,  # noqa: ANN401  # open-ended optional fields passed through to _build_listing_payload
) -> ToolResult:
    """Update an existing Reverb listing."""
    if not listing_id:
        return error_result("validation_error", "listing_id is required.")

    payload = _build_listing_payload(**kwargs)
    try:
        response = client.put(f"/listings/{listing_id}", json_body=payload)
    except ReverbMCPError as exc:
        logger.exception("update_listing failed")
        return error_result("api_error", str(exc))

    return _write_result(response)


def publish_listing(client: ReverbClient, *, listing_id: int) -> ToolResult:
    """Publish a draft listing."""
    if not listing_id:
        return error_result("validation_error", "listing_id is required.")

    try:
        client.put(f"/listings/{listing_id}", json_body={"publish": "true"})
    except ReverbMCPError as exc:
        logger.exception("publish_listing failed")
        return error_result("api_error", str(exc))

    return success_result({"listing_id": listing_id, "published": True})


def end_listing(client: ReverbClient, *, listing_id: int, reason: str) -> ToolResult:
    """End a listing with a reason (not_sold or reverb_sale)."""
    if not listing_id:
        return error_result("validation_error", "listing_id is required.")
    if reason not in _VALID_END_REASONS:
        return error_result(
            "validation_error",
            f"reason must be one of: {', '.join(sorted(_VALID_END_REASONS))}.",
        )

    try:
        client.put(
            f"/my/listings/{listing_id}/state/end",
            json_body={"reason": reason},
        )
    except ReverbMCPError as exc:
        logger.exception("end_listing failed")
        return error_result("api_error", str(exc))

    return success_result({"listing_id": listing_id, "ended": True})


def get_listing(client: ReverbClient, *, listing_id: int) -> ToolResult:
    """Fetch a single listing by ID."""
    if not listing_id:
        return error_result("validation_error", "listing_id is required.")

    try:
        response = client.get(f"/listings/{listing_id}")
    except ReverbMCPError as exc:
        logger.exception("get_listing failed")
        return error_result("api_error", str(exc))

    _fields = (
        "id",
        "title",
        "make",
        "model",
        "condition",
        "price",
        "state",
        "photos",
        "sku",
        "slug",
        "description",
        "offers_enabled",
        "inventory",
        "categories",
    )
    return success_result(
        {
            **{k: response[k] for k in _fields if k in response},
            "_links": response.get("_links", {}),
        }
    )


@_cached
def find_my_listings(
    client: ReverbClient,
    *,
    sku: str | None = None,
    state: str | None = None,
    query: str | None = None,
    per_page: int | None = None,
) -> ToolResult:
    """Fetch the seller's own listings. Defaults to state=all per API pitfalls.

    Fetches all pages. Pass force_refresh=True to bypass the cache.
    """
    params: dict[str, Any] = {
        "state": state or "all",
        "per_page": per_page if per_page is not None else _DEFAULT_PER_PAGE,
    }
    if sku:
        params["sku"] = sku
    if query:
        params["query"] = query

    try:
        items = paginate_all(
            client,
            "/my/listings",
            params=params,
            result_key="listings",
        )
    except ReverbMCPError as exc:
        logger.exception("find_my_listings failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "listings": [slim_listing(listing, _LISTING_FIELDS) for listing in items],
            "total": len(items),
        }
    )


def delete_draft(client: ReverbClient, *, listing_id: int) -> ToolResult:
    """Delete a draft listing. Only drafts can be deleted."""
    if not listing_id:
        return error_result("validation_error", "listing_id is required.")

    try:
        client.delete(f"/listings/{listing_id}")
    except ReverbMCPError as exc:
        logger.exception("delete_draft failed")
        return error_result("api_error", str(exc))

    return success_result({"deleted": True, "listing_id": listing_id})


def update_listing_images(
    client: ReverbClient,
    *,
    listing_id: int,
    photos: list[str],
    photo_upload_method: str | None = None,
) -> ToolResult:
    """Update listing images. First URL = hero image."""
    if not listing_id:
        return error_result("validation_error", "listing_id is required.")
    if not photos:
        return error_result("validation_error", "photos list is required.")

    payload: dict[str, Any] = {"photos": photos}
    if photo_upload_method:
        payload["photo_upload_method"] = photo_upload_method

    try:
        client.put(f"/listings/{listing_id}", json_body=payload)
    except ReverbMCPError as exc:
        logger.exception("update_listing_images failed")
        return error_result("api_error", str(exc))

    return success_result({"listing_id": listing_id, "updated": True})


def delete_listing_image(client: ReverbClient, *, listing_id: int, image_id: int) -> ToolResult:
    """Delete a single image from a listing."""
    if not listing_id:
        return error_result("validation_error", "listing_id is required.")
    if not image_id:
        return error_result("validation_error", "image_id is required.")

    try:
        client.delete(f"/listings/{listing_id}/images/{image_id}")
    except ReverbMCPError as exc:
        logger.exception("delete_listing_image failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "deleted": True,
            "listing_id": listing_id,
            "image_id": image_id,
        }
    )


def bump_listing(client: ReverbClient, *, listing_id: int) -> ToolResult:
    """Bump a listing to the top of search results."""
    if not listing_id:
        return error_result("validation_error", "listing_id is required.")

    try:
        client.post(f"/my/listings/{listing_id}/bump")
    except ReverbMCPError as exc:
        logger.exception("bump_listing failed")
        return error_result("api_error", str(exc))

    return success_result({"listing_id": listing_id, "bumped": True})


def create_sale(
    client: ReverbClient,
    *,
    listing_id: int,
    percentage: int | None = None,
    sale_price: str | None = None,
) -> ToolResult:
    """Create a sale on a listing."""
    if not listing_id:
        return error_result("validation_error", "listing_id is required.")

    payload: dict[str, Any] = {}
    if percentage is not None:
        payload["percentage"] = percentage
    if sale_price is not None:
        payload["sale_price"] = sale_price

    try:
        client.post(f"/my/listings/{listing_id}/sales", json_body=payload)
    except ReverbMCPError as exc:
        logger.exception("create_sale failed")
        return error_result("api_error", str(exc))

    return success_result({"listing_id": listing_id, "created": True})


def send_direct_offer(  # noqa: PLR0911  # early-return pattern for validation and error branches
    client: ReverbClient,
    *,
    listing_id: int,
    price_amount: str,
    price_currency: str,
    shipping_amount: str | None = None,
) -> ToolResult:
    """Send a direct offer to a potential buyer for a listing.

    Fetches the listing to retrieve the make_offer HAL link, then POSTs
    the offer payload to that URL.
    """
    if not listing_id:
        return error_result("validation_error", "listing_id is required.")
    if not price_amount:
        return error_result("validation_error", "price_amount is required.")
    if not price_currency:
        return error_result("validation_error", "price_currency is required.")

    try:
        listing = client.get(f"/listings/{listing_id}")
    except ReverbMCPError as exc:
        logger.exception("send_direct_offer: failed to fetch listing")
        return error_result("api_error", str(exc))

    offer_href: str | None = listing.get("_links", {}).get("make_offer", {}).get("href")
    if not offer_href:
        return error_result(
            "validation_error",
            "Listing does not have a make_offer link. Direct offers may not be available for this listing.",
        )

    payload: dict[str, Any] = {
        "price": {"amount": price_amount, "currency": price_currency},
    }
    if shipping_amount is not None:
        payload["shipping_price"] = {"amount": shipping_amount, "currency": price_currency}

    try:
        client.post(offer_href, json_body=payload)
    except ReverbMCPError as exc:
        logger.exception("send_direct_offer: failed to submit offer")
        return error_result("api_error", str(exc))

    return success_result({"listing_id": listing_id, "price_amount": price_amount, "offered": True})


def _build_listing_payload(**kwargs: Any) -> dict[str, Any]:  # noqa: ANN401  # open-ended fields mirror the Reverb API's flexible listing schema
    """Build the API payload with proper nesting per Reverb API spec."""
    payload: dict[str, Any] = {}

    if kwargs.get("price_amount") and kwargs.get("price_currency"):
        payload["price"] = {
            "amount": kwargs["price_amount"],
            "currency": kwargs["price_currency"],
        }

    if kwargs.get("condition_uuid"):
        payload["condition"] = {"uuid": kwargs["condition_uuid"]}

    if kwargs.get("category_uuids"):
        payload["categories"] = [{"uuid": uid} for uid in kwargs["category_uuids"]]

    if kwargs.get("videos"):
        payload["videos"] = [{"link": url} for url in kwargs["videos"]]

    _direct_fields = [
        "make",
        "model",
        "description",
        "photos",
        "shipping_profile_id",
        "sku",
        "year",
        "finish",
        "offers_enabled",
        "has_inventory",
        "inventory",
        "upc",
        "upc_does_not_apply",
    ]
    for field in _direct_fields:
        value = kwargs.get(field)
        if value is not None:
            payload[field] = value

    return payload
