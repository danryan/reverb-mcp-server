from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from reverb_mcp.exceptions import ReverbMCPError
from reverb_mcp.utils.errors import ToolResult, error_result, success_result

if TYPE_CHECKING:
    from reverb_mcp.client import ReverbClient

logger = logging.getLogger(__name__)

_VALID_ACTIONS = {"accept", "reject", "counter"}


def get_negotiations(
    client: ReverbClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
) -> ToolResult:
    """Fetch all pending negotiations."""
    params: dict[str, Any] = {}
    if page is not None:
        params["page"] = page
    if per_page is not None:
        params["per_page"] = per_page

    try:
        response = client.get("/my/negotiations", params=params)
    except ReverbMCPError as exc:
        logger.exception("get_negotiations failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "negotiations": response.get("negotiations", []),
            "total": response.get("total", 0),
            "_links": response.get("_links", {}),
        }
    )


def respond_to_offer(
    client: ReverbClient,
    *,
    negotiation_id: int,
    action: str,
    counter_price: str | None = None,
) -> ToolResult:
    """Respond to an offer: accept, reject, or counter."""
    if not negotiation_id:
        return error_result("validation_error", "negotiation_id is required.")
    if action not in _VALID_ACTIONS:
        return error_result(
            "validation_error",
            f"action must be one of: {', '.join(sorted(_VALID_ACTIONS))}.",
        )
    if action == "counter" and not counter_price:
        return error_result(
            "validation_error",
            "counter_price is required when action is counter.",
        )

    payload: dict[str, Any] = {"action": action}
    if counter_price:
        payload["counter_price"] = counter_price

    try:
        client.post(
            f"/my/negotiations/{negotiation_id}/{action}",
            json_body=payload,
        )
    except ReverbMCPError as exc:
        logger.exception("respond_to_offer failed")
        return error_result("api_error", str(exc))

    return success_result({"negotiation_id": negotiation_id, "action": action})
