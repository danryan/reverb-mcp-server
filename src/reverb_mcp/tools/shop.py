from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from reverb_mcp.exceptions import ReverbMCPError
from reverb_mcp.utils.errors import ToolResult, error_result, success_result

if TYPE_CHECKING:
    from reverb_mcp.client import ReverbClient

logger = logging.getLogger(__name__)

_MIN_RATING = 1
_MAX_RATING = 5


def get_shop(client: ReverbClient) -> ToolResult:
    """Fetch the seller's shop profile."""
    try:
        response = client.get("/shop")
    except ReverbMCPError as exc:
        logger.exception("get_shop failed")
        return error_result("api_error", str(exc))

    _fields = (
        "id",
        "name",
        "slug",
        "description",
        "website",
        "location",
        "preferred_seller",
        "rating_score",
        "feedback_count",
        "listing_conditions",
    )
    return success_result(
        {
            **{k: response[k] for k in _fields if k in response},
            "_links": response.get("_links", {}),
        }
    )


# --- Vacation Mode ---


def enable_vacation_mode(client: ReverbClient) -> ToolResult:
    """Enable vacation mode for the shop."""
    try:
        client.post("/shop/vacation")
    except ReverbMCPError as exc:
        logger.exception("enable_vacation_mode failed")
        return error_result("api_error", str(exc))

    return success_result({"vacation": True})


def disable_vacation_mode(client: ReverbClient) -> ToolResult:
    """Disable vacation mode for the shop."""
    try:
        client.delete("/shop/vacation")
    except ReverbMCPError as exc:
        logger.exception("disable_vacation_mode failed")
        return error_result("api_error", str(exc))

    return success_result({"vacation": False})


def get_vacation_status(client: ReverbClient) -> ToolResult:
    """Check the current vacation mode status."""
    try:
        response = client.get("/shop/vacation")
    except ReverbMCPError as exc:
        logger.exception("get_vacation_status failed")
        return error_result("api_error", str(exc))

    return success_result({"vacation": response.get("vacation")})


# --- Messages ---


def get_messages(
    client: ReverbClient,
    *,
    unread_only: bool | None = None,
    page: int | None = None,
    per_page: int | None = None,
) -> ToolResult:
    """Fetch conversations/messages."""
    params: dict[str, Any] = {}
    if unread_only is not None:
        params["unread_only"] = unread_only
    if page is not None:
        params["page"] = page
    if per_page is not None:
        params["per_page"] = per_page

    try:
        response = client.get("/my/conversations", params=params)
    except ReverbMCPError as exc:
        logger.exception("get_messages failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "conversations": response.get("conversations", []),
            "_links": response.get("_links", {}),
        }
    )


def reply_to_message(
    client: ReverbClient,
    *,
    conversation_id: int,
    body: str,
) -> ToolResult:
    """Reply to a conversation."""
    if not conversation_id:
        return error_result("validation_error", "conversation_id is required.")
    if not body:
        return error_result("validation_error", "body is required.")

    try:
        client.post(
            f"/my/conversations/{conversation_id}/messages",
            json_body={"body": body},
        )
    except ReverbMCPError as exc:
        logger.exception("reply_to_message failed")
        return error_result("api_error", str(exc))

    return success_result({"conversation_id": conversation_id, "sent": True})


def mark_message_read(client: ReverbClient, *, conversation_id: int) -> ToolResult:
    """Mark a conversation as read."""
    if not conversation_id:
        return error_result("validation_error", "conversation_id is required.")

    try:
        client.put(
            f"/my/conversations/{conversation_id}",
            json_body={"read": True},
        )
    except ReverbMCPError as exc:
        logger.exception("mark_message_read failed")
        return error_result("api_error", str(exc))

    return success_result({"conversation_id": conversation_id, "read": True})


# --- Feedback ---


def get_feedback_received(
    client: ReverbClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
) -> ToolResult:
    """Fetch feedback received by the seller."""
    params: dict[str, Any] = {}
    if page is not None:
        params["page"] = page
    if per_page is not None:
        params["per_page"] = per_page

    try:
        response = client.get("/my/feedback/received", params=params)
    except ReverbMCPError as exc:
        logger.exception("get_feedback_received failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "feedbacks": response.get("feedbacks", []),
            "_links": response.get("_links", {}),
        }
    )


def get_feedback_sent(
    client: ReverbClient,
    *,
    page: int | None = None,
    per_page: int | None = None,
) -> ToolResult:
    """Fetch feedback sent by the seller."""
    params: dict[str, Any] = {}
    if page is not None:
        params["page"] = page
    if per_page is not None:
        params["per_page"] = per_page

    try:
        response = client.get("/my/feedback/sent", params=params)
    except ReverbMCPError as exc:
        logger.exception("get_feedback_sent failed")
        return error_result("api_error", str(exc))

    return success_result(
        {
            "feedbacks": response.get("feedbacks", []),
            "_links": response.get("_links", {}),
        }
    )


def leave_feedback(
    client: ReverbClient,
    *,
    order_id: str,
    rating: int,
    message: str,
) -> ToolResult:
    """Leave feedback for a buyer."""
    if not order_id:
        return error_result("validation_error", "order_id is required.")
    if not (_MIN_RATING <= rating <= _MAX_RATING):
        return error_result(
            "validation_error",
            f"rating must be between {_MIN_RATING} and {_MAX_RATING}.",
        )
    if not message:
        return error_result("validation_error", "message is required.")

    try:
        client.post(
            f"/orders/{order_id}/feedback/buyer",
            json_body={"rating": rating, "message": message},
        )
    except ReverbMCPError as exc:
        logger.exception("leave_feedback failed")
        return error_result("api_error", str(exc))

    return success_result({"order_id": order_id, "rating": rating, "submitted": True})
