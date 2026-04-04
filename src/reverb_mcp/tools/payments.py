from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from reverb_mcp.exceptions import ReverbMCPError
from reverb_mcp.utils.errors import ToolResult, error_result, success_result

if TYPE_CHECKING:
    from reverb_mcp.client import ReverbClient

logger = logging.getLogger(__name__)


def get_payouts(
    client: ReverbClient,
    *,
    created_start_date: str | None = None,
    created_end_date: str | None = None,
    page: int | None = None,
    per_page: int | None = None,
) -> ToolResult:
    """Fetch seller payouts."""
    params: dict[str, Any] = {}
    if created_start_date:
        params["created_start_date"] = created_start_date
    if created_end_date:
        params["created_end_date"] = created_end_date
    if page is not None:
        params["page"] = page
    if per_page is not None:
        params["per_page"] = per_page

    try:
        response = client.get("/my/payouts", params=params)
    except ReverbMCPError as exc:
        logger.exception("get_payouts failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "payouts": response.get("payouts", []),
            "_links": response.get("_links", {}),
        }
    )


def get_payout_line_items(
    client: ReverbClient,
    *,
    payout_id: str,
    page: int | None = None,
    per_page: int | None = None,
) -> ToolResult:
    """Fetch line items for a specific payout."""
    if not payout_id:
        return error_result("validation_error", "payout_id is required.")

    params: dict[str, Any] = {}
    if page is not None:
        params["page"] = page
    if per_page is not None:
        params["per_page"] = per_page

    try:
        response = client.get(f"/my/payouts/{payout_id}/line_items", params=params)
    except ReverbMCPError as exc:
        logger.exception("get_payout_line_items failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "line_items": response.get("line_items", []),
            "total": response.get("total", 0),
            "_links": response.get("_links", {}),
        }
    )


def get_order_payments(client: ReverbClient, *, order_id: str) -> ToolResult:
    """Fetch payment details for a specific order."""
    if not order_id:
        return error_result("validation_error", "order_id is required.")

    try:
        response = client.get("/my/payments/selling", params={"order_id": order_id})
    except ReverbMCPError as exc:
        logger.exception("get_order_payments failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "payments": response.get("payments", []),
            "total": response.get("total", 0),
            "_links": response.get("_links", {}),
        }
    )
