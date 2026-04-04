from __future__ import annotations

import json
import logging
import sys
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

from mcp.server.fastmcp import FastMCP

from reverb_mcp import config
from reverb_mcp.client import ReverbClient
from reverb_mcp.prompts.templates import get_prompt_body
from reverb_mcp.resources.provider import read_resource
from reverb_mcp.tools import (
    listings,
    negotiations,
    orders,
    payments,
    pricing,
    reference,
    shop,
)

logger = logging.getLogger(__name__)

# Module-level client, initialized during lifespan
_client: ReverbClient | None = None


def _get_client() -> ReverbClient:
    """Get the shared ReverbClient instance."""
    if _client is None:
        msg = "ReverbClient not initialized — server not started"
        raise RuntimeError(msg)
    return _client


@asynccontextmanager
async def _lifespan(server: FastMCP) -> AsyncIterator[None]:  # noqa: ARG001
    """Initialize shared resources on startup."""
    global _client
    _client = ReverbClient()
    yield
    _client = None


mcp = FastMCP("reverb", lifespan=_lifespan)


# Reference Tools


@mcp.tool()
def get_categories() -> str:
    """Fetch all Reverb listing categories with UUIDs."""
    return json.dumps(reference.get_categories(_get_client()))


@mcp.tool()
def get_listing_conditions() -> str:
    """Fetch all Reverb listing condition tiers with UUIDs."""
    return json.dumps(reference.get_listing_conditions(_get_client()))


@mcp.tool()
def get_shipping_regions() -> str:
    """Fetch all Reverb shipping regions."""
    return json.dumps(reference.get_shipping_regions(_get_client()))


@mcp.tool()
def get_currencies() -> str:
    """Fetch all Reverb listing currencies."""
    return json.dumps(reference.get_currencies(_get_client()))


# Pricing Tools


@mcp.tool()
def search_listings(  # noqa: PLR0913
    query: str | None = None,
    *,
    category_uuid: str | None = None,
    condition: str | None = None,
    price_min: str | None = None,
    price_max: str | None = None,
    make: str | None = None,
    model: str | None = None,
    year: str | None = None,
    sort: str | None = None,
    state: str | None = None,
    per_page: int | None = None,
) -> str:
    """Search Reverb listings. Fetches all pages up to SEARCH_MAX_RESULTS (default 100)."""
    return json.dumps(
        pricing.search_listings(
            _get_client(),
            query=query,
            category_uuid=category_uuid,
            condition=condition,
            price_min=price_min,
            price_max=price_max,
            make=make,
            model=model,
            year=year,
            sort=sort,
            state=state,
            per_page=per_page,
        )
    )


@mcp.tool()
def search_sold_listings(  # noqa: PLR0913
    query: str,
    *,
    category_uuid: str | None = None,
    condition: str | None = None,
    price_min: str | None = None,
    price_max: str | None = None,
    make: str | None = None,
    model: str | None = None,
    year: str | None = None,
    sort: str | None = None,
    per_page: int | None = None,
) -> str:
    """Search recently sold listings. Convenience wrapper with state=sold forced."""
    return json.dumps(
        pricing.search_sold_listings(
            _get_client(),
            query=query,
            category_uuid=category_uuid,
            condition=condition,
            price_min=price_min,
            price_max=price_max,
            make=make,
            model=model,
            year=year,
            sort=sort,
            per_page=per_page,
        )
    )


@mcp.tool()
def get_price_guide(query: str) -> str:
    """Fetch Reverb price guide / comparison shopping data."""
    return json.dumps(pricing.get_price_guide(_get_client(), query=query))


@mcp.tool()
def find_deals(  # noqa: PLR0913
    *,
    category_uuid: str | None = None,
    query: str | None = None,
    max_price: str | None = None,
    condition: str | None = None,
    min_discount_pct: int = 15,
    min_profit_usd: float = 20.0,
    min_comps: int = 5,
) -> str:
    """Find underpriced listings by comparing active prices to recent sold medians.

    Scans active listings in a category or keyword search, fetches sold comps
    per unique make+model, and returns items priced below market median, ranked
    by estimated profit after fees.

    At least one of query or category_uuid is required.
    """
    return json.dumps(
        pricing.find_deals(
            _get_client(),
            category_uuid=category_uuid,
            query=query,
            max_price=max_price,
            condition=condition,
            min_discount_pct=min_discount_pct,
            min_profit_usd=min_profit_usd,
            min_comps=min_comps,
        )
    )


# Listing Tools


@mcp.tool()
def create_listing(  # noqa: PLR0913
    make: str,
    model: str,
    condition_uuid: str,
    price_amount: str,
    price_currency: str,
    *,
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
) -> str:
    """Create a new Reverb listing (draft by default)."""
    return json.dumps(
        listings.create_listing(
            _get_client(),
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
    )


@mcp.tool()
def update_listing(  # noqa: PLR0913
    listing_id: int,
    *,
    make: str | None = None,
    model: str | None = None,
    condition_uuid: str | None = None,
    price_amount: str | None = None,
    price_currency: str | None = None,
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
) -> str:
    """Update an existing Reverb listing."""
    return json.dumps(
        listings.update_listing(
            _get_client(),
            listing_id=listing_id,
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
    )


@mcp.tool()
def publish_listing(listing_id: int) -> str:
    """Publish a draft listing."""
    return json.dumps(listings.publish_listing(_get_client(), listing_id=listing_id))


@mcp.tool()
def end_listing(listing_id: int, reason: str) -> str:
    """End a listing (not_sold or reverb_sale)."""
    return json.dumps(listings.end_listing(_get_client(), listing_id=listing_id, reason=reason))


@mcp.tool()
def get_listing(listing_id: int) -> str:
    """Fetch a single listing by ID."""
    return json.dumps(listings.get_listing(_get_client(), listing_id=listing_id))


@mcp.tool()
def find_my_listings(
    *,
    sku: str | None = None,
    state: str | None = None,
    query: str | None = None,
    per_page: int | None = None,
    force_refresh: bool = False,
) -> str:
    """Fetch your own listings. Defaults to state=all. Set force_refresh=true to bypass cache."""
    return json.dumps(
        listings.find_my_listings(  # type: ignore[call-arg]  # force_refresh is popped by make_cached wrapper
            _get_client(),
            sku=sku,
            state=state,
            query=query,
            per_page=per_page,
            force_refresh=force_refresh,
        )
    )


@mcp.tool()
def delete_draft(listing_id: int) -> str:
    """Delete a draft listing. Only drafts can be deleted."""
    return json.dumps(listings.delete_draft(_get_client(), listing_id=listing_id))


@mcp.tool()
def update_listing_images(
    listing_id: int,
    photos: list[str],
    *,
    photo_upload_method: str | None = None,
) -> str:
    """Update listing images. First URL = hero image."""
    return json.dumps(
        listings.update_listing_images(
            _get_client(),
            listing_id=listing_id,
            photos=photos,
            photo_upload_method=photo_upload_method,
        )
    )


@mcp.tool()
def delete_listing_image(listing_id: int, image_id: int) -> str:
    """Delete a single image from a listing."""
    return json.dumps(listings.delete_listing_image(_get_client(), listing_id=listing_id, image_id=image_id))


@mcp.tool()
def bump_listing(listing_id: int) -> str:
    """Bump a listing to the top of search results."""
    return json.dumps(listings.bump_listing(_get_client(), listing_id=listing_id))


@mcp.tool()
def create_sale(
    listing_id: int,
    *,
    percentage: int | None = None,
    sale_price: str | None = None,
) -> str:
    """Create a sale on a listing."""
    return json.dumps(
        listings.create_sale(_get_client(), listing_id=listing_id, percentage=percentage, sale_price=sale_price)
    )


@mcp.tool()
def send_direct_offer(
    listing_id: int,
    price_amount: str,
    price_currency: str,
    *,
    shipping_amount: str | None = None,
) -> str:
    """Send a seller-initiated direct offer to a potential buyer."""
    return json.dumps(
        listings.send_direct_offer(
            _get_client(),
            listing_id=listing_id,
            price_amount=price_amount,
            price_currency=price_currency,
            shipping_amount=shipping_amount,
        )
    )


# Order Tools


@mcp.tool()
def get_orders(
    *,
    updated_start_date: str | None = None,
    updated_end_date: str | None = None,
    page: int | None = None,
    per_page: int | None = None,
) -> str:
    """Fetch all selling orders."""
    return json.dumps(
        orders.get_orders(
            _get_client(),
            updated_start_date=updated_start_date,
            updated_end_date=updated_end_date,
            page=page,
            per_page=per_page,
        )
    )


@mcp.tool()
def get_orders_awaiting_shipment(
    *,
    page: int | None = None,
    per_page: int | None = None,
) -> str:
    """Fetch orders awaiting shipment."""
    return json.dumps(orders.get_orders_awaiting_shipment(_get_client(), page=page, per_page=per_page))


@mcp.tool()
def get_order(order_id: str) -> str:
    """Fetch a single order by ID."""
    return json.dumps(orders.get_order(_get_client(), order_id=order_id))


@mcp.tool()
def ship_order(
    order_id: str,
    provider: str,
    tracking_number: str,
    *,
    send_notification: bool | None = None,
) -> str:
    """Mark an order as shipped with tracking info."""
    return json.dumps(
        orders.ship_order(
            _get_client(),
            order_id=order_id,
            provider=provider,
            tracking_number=tracking_number,
            send_notification=send_notification,
        )
    )


@mcp.tool()
def mark_picked_up(order_id: str) -> str:
    """Mark an order as picked up (local pickup)."""
    return json.dumps(orders.mark_picked_up(_get_client(), order_id=order_id))


# Negotiation Tools


@mcp.tool()
def get_negotiations(
    *,
    page: int | None = None,
    per_page: int | None = None,
) -> str:
    """Fetch all pending negotiations/offers."""
    return json.dumps(negotiations.get_negotiations(_get_client(), page=page, per_page=per_page))


@mcp.tool()
def respond_to_offer(
    negotiation_id: int,
    action: str,
    *,
    counter_price: str | None = None,
) -> str:
    """Respond to an offer: accept, reject, or counter."""
    return json.dumps(
        negotiations.respond_to_offer(
            _get_client(),
            negotiation_id=negotiation_id,
            action=action,
            counter_price=counter_price,
        )
    )


# Shop Tools


@mcp.tool()
def get_shop() -> str:
    """Fetch your shop profile."""
    return json.dumps(shop.get_shop(_get_client()))


@mcp.tool()
def enable_vacation_mode() -> str:
    """Enable vacation mode for your shop."""
    return json.dumps(shop.enable_vacation_mode(_get_client()))


@mcp.tool()
def disable_vacation_mode() -> str:
    """Disable vacation mode for your shop."""
    return json.dumps(shop.disable_vacation_mode(_get_client()))


@mcp.tool()
def get_vacation_status() -> str:
    """Check vacation mode status."""
    return json.dumps(shop.get_vacation_status(_get_client()))


@mcp.tool()
def get_messages(
    *,
    unread_only: bool | None = None,
    page: int | None = None,
    per_page: int | None = None,
) -> str:
    """Fetch conversations/messages."""
    return json.dumps(shop.get_messages(_get_client(), unread_only=unread_only, page=page, per_page=per_page))


@mcp.tool()
def reply_to_message(conversation_id: int, body: str) -> str:
    """Reply to a conversation."""
    return json.dumps(shop.reply_to_message(_get_client(), conversation_id=conversation_id, body=body))


@mcp.tool()
def mark_message_read(conversation_id: int) -> str:
    """Mark a conversation as read."""
    return json.dumps(shop.mark_message_read(_get_client(), conversation_id=conversation_id))


@mcp.tool()
def get_feedback_received(
    *,
    page: int | None = None,
    per_page: int | None = None,
) -> str:
    """Fetch feedback received."""
    return json.dumps(shop.get_feedback_received(_get_client(), page=page, per_page=per_page))


@mcp.tool()
def get_feedback_sent(
    *,
    page: int | None = None,
    per_page: int | None = None,
) -> str:
    """Fetch feedback sent."""
    return json.dumps(shop.get_feedback_sent(_get_client(), page=page, per_page=per_page))


@mcp.tool()
def leave_feedback(order_id: str, rating: int, message: str) -> str:
    """Leave feedback for a buyer."""
    return json.dumps(shop.leave_feedback(_get_client(), order_id=order_id, rating=rating, message=message))


# Payment Tools


@mcp.tool()
def get_payouts(
    *,
    created_start_date: str | None = None,
    created_end_date: str | None = None,
    page: int | None = None,
    per_page: int | None = None,
) -> str:
    """Fetch seller payouts."""
    return json.dumps(
        payments.get_payouts(
            _get_client(),
            created_start_date=created_start_date,
            created_end_date=created_end_date,
            page=page,
            per_page=per_page,
        )
    )


@mcp.tool()
def get_payout_line_items(
    payout_id: str,
    *,
    page: int | None = None,
    per_page: int | None = None,
) -> str:
    """Fetch line items for a specific payout."""
    return json.dumps(payments.get_payout_line_items(_get_client(), payout_id=payout_id, page=page, per_page=per_page))


@mcp.tool()
def get_order_payments(order_id: str) -> str:
    """Fetch payment details for a specific order."""
    return json.dumps(payments.get_order_payments(_get_client(), order_id=order_id))


# Resources


@mcp.resource("reverb://shop/profile", name="Shop Profile", mime_type="application/json")
def resource_shop_profile() -> str:
    """Current seller shop profile from Reverb."""
    return read_resource("reverb://shop/profile", _get_client())


@mcp.resource("reverb://reference/conditions", name="Listing Conditions", mime_type="application/json")
def resource_conditions() -> str:
    """All Reverb listing condition tiers with UUIDs."""
    return read_resource("reverb://reference/conditions", _get_client())


@mcp.resource("reverb://reference/categories", name="Categories", mime_type="application/json")
def resource_categories() -> str:
    """Flat list of all Reverb listing categories with UUIDs."""
    return read_resource("reverb://reference/categories", _get_client())


@mcp.resource("reverb://reference/shipping-regions", name="Shipping Regions", mime_type="application/json")
def resource_shipping_regions() -> str:
    """All Reverb shipping regions."""
    return read_resource("reverb://reference/shipping-regions", _get_client())


# Prompts


@mcp.prompt()
def price_my_item(make: str, model: str, condition: str = "any condition") -> str:
    """Research market value for a specific item and recommend a list price."""
    return get_prompt_body("price_my_item", {"make": make, "model": model, "condition": condition})


@mcp.prompt()
def create_optimized_listing(make: str, model: str, condition: str, price: str) -> str:
    """Create a keyword-optimized Reverb listing as a draft."""
    return get_prompt_body(
        "create_optimized_listing",
        {"make": make, "model": model, "condition": condition, "price": price},
    )


@mcp.prompt()
def daily_seller_dashboard() -> str:
    """Summarize all action items: orders to ship, offers to respond to, unread messages."""
    return get_prompt_body("daily_seller_dashboard", {})


@mcp.prompt()
def competitive_analysis(make: str, model: str) -> str:
    """Analyze active and sold listings to produce a market positioning recommendation."""
    return get_prompt_body("competitive_analysis", {"make": make, "model": model})


@mcp.prompt()
def find_arbitrage_deals(
    *,
    query: str = "",
    category_uuid: str = "",
    max_price: str = "",
    condition: str = "",
    min_discount_pct: str = "15",
) -> str:
    """Find underpriced listings by comparing active prices to recent sold medians."""
    return get_prompt_body(
        "find_arbitrage_deals",
        {
            "query": query,
            "category_uuid": category_uuid,
            "max_price": max_price,
            "condition": condition,
            "min_discount_pct": min_discount_pct,
        },
    )


@mcp.prompt()
def scan_my_listings_for_underpricing(
    *,
    category: str = "",
    min_gap_pct: str = "10",
) -> str:
    """Scan active listings and flag any priced below the current market median."""
    return get_prompt_body(
        "scan_my_listings_for_underpricing",
        {"category": category, "min_gap_pct": min_gap_pct},
    )


# Entry Point


def _configure_logging() -> None:
    """Configure stdlib logging for the MCP server.

    All output goes to stderr to avoid polluting the stdio JSON-RPC stream.
    Level is controlled by the LOG_LEVEL environment variable (default: info).
    """
    level_name = config.LOG_LEVEL.upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        stream=sys.stderr,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )


def main() -> None:
    """CLI entry point for the MCP server."""
    _configure_logging()
    mcp.run()
