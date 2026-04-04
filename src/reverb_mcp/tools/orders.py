from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from reverb_mcp.exceptions import ReverbMCPError
from reverb_mcp.utils.errors import ToolResult, error_result, success_result

if TYPE_CHECKING:
    from reverb_mcp.client import ReverbClient

logger = logging.getLogger(__name__)

_DEFAULT_PER_PAGE = 10

_ORDER_FIELDS = {
    "id",
    "order_number",
    "status",
    "created_at",
    "updated_at",
    "amount_product",
    "amount_product_subtotal",
    "amount_tax",
    "amount_shipping",
    "amount_total",
    "buyer_name",
    "shipping",
    "listing",
}


def _slim_order(order: dict[str, Any]) -> dict[str, Any]:
    slim = {k: v for k, v in order.items() if k in _ORDER_FIELDS}
    if "listing" in slim and isinstance(slim["listing"], dict):
        slim["listing"] = {k: v for k, v in slim["listing"].items() if k in {"id", "title", "make", "model", "slug"}}
    return slim


def get_orders(
    client: ReverbClient,
    *,
    updated_start_date: str | None = None,
    updated_end_date: str | None = None,
    page: int | None = None,
    per_page: int | None = None,
) -> ToolResult:
    """Fetch all selling orders."""
    params: dict[str, Any] = {
        "per_page": per_page if per_page is not None else _DEFAULT_PER_PAGE,
    }
    if updated_start_date:
        params["updated_start_date"] = updated_start_date
    if updated_end_date:
        params["updated_end_date"] = updated_end_date
    if page is not None:
        params["page"] = page

    try:
        response = client.get("/my/orders/selling/all", params=params)
    except ReverbMCPError as exc:
        logger.exception("get_orders failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "orders": [_slim_order(o) for o in response.get("orders", [])],
            "total": response.get("total", 0),
            "current_page": response.get("current_page", 1),
            "total_pages": response.get("total_pages", 1),
        }
    )


def get_orders_awaiting_shipment(
    client: ReverbClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
) -> ToolResult:
    """Fetch orders awaiting shipment."""
    params: dict[str, Any] = {
        "per_page": per_page if per_page is not None else _DEFAULT_PER_PAGE,
    }
    if page is not None:
        params["page"] = page

    try:
        response = client.get("/my/orders/selling/awaiting_shipment", params=params)
    except ReverbMCPError as exc:
        logger.exception("get_orders_awaiting_shipment failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "orders": [_slim_order(o) for o in response.get("orders", [])],
            "total": response.get("total", 0),
            "current_page": response.get("current_page", 1),
            "total_pages": response.get("total_pages", 1),
        }
    )


def get_order(client: ReverbClient, *, order_id: str) -> ToolResult:
    """Fetch a single order by ID."""
    if not order_id:
        return error_result("validation_error", "order_id is required.")

    try:
        response = client.get(f"/my/orders/selling/{order_id}")
    except ReverbMCPError as exc:
        logger.exception("get_order failed")
        return error_result("api_error", str(exc))

    return success_result(_slim_order(response))


def ship_order(
    client: ReverbClient,
    *,
    order_id: str,
    provider: str,
    tracking_number: str,
    send_notification: bool | None = None,
) -> ToolResult:
    """Mark an order as shipped with tracking info."""
    for field_name, value in [
        ("order_id", order_id),
        ("provider", provider),
        ("tracking_number", tracking_number),
    ]:
        if not value:
            return error_result("validation_error", f"{field_name} is required.")

    payload: dict[str, Any] = {
        "provider": provider,
        "tracking_number": tracking_number,
    }
    if send_notification is not None:
        payload["send_notification"] = send_notification

    try:
        client.post(f"/my/orders/selling/{order_id}/ship", json_body=payload)
    except ReverbMCPError as exc:
        logger.exception("ship_order failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "order_id": order_id,
            "provider": provider,
            "tracking_number": tracking_number,
            "shipped": True,
        }
    )


def mark_picked_up(client: ReverbClient, *, order_id: str) -> ToolResult:
    """Mark an order as picked up (local pickup)."""
    if not order_id:
        return error_result("validation_error", "order_id is required.")

    try:
        client.post(f"/my/orders/selling/{order_id}/mark_picked_up")
    except ReverbMCPError as exc:
        logger.exception("mark_picked_up failed")
        return error_result("api_error", str(exc))

    return success_result({"order_id": order_id, "picked_up": True})
