from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, TypedDict

if TYPE_CHECKING:
    import requests

HTTP_SERVER_ERROR = 500


class ErrorInfo(TypedDict, total=False):
    """Structured error information returned in ToolResult."""

    code: str
    message: str
    details: str


class ToolResult(TypedDict):
    """Standard return type for all MCP tool handlers."""

    success: bool
    data: dict[str, Any]
    error: ErrorInfo | None


def success_result(data: dict[str, Any]) -> ToolResult:
    """Wrap successful data in a ToolResult."""
    return ToolResult(success=True, data=data, error=None)


def error_result(code: str, message: str) -> ToolResult:
    """Wrap an error in a ToolResult."""
    return ToolResult(
        success=False,
        data={},
        error=ErrorInfo(code=code, message=message),
    )


def normalize_error(response: requests.Response) -> ToolResult:
    """Convert a non-2xx response into a standardized ToolResult."""
    error: ErrorInfo
    match response.status_code:
        case 401:
            error = ErrorInfo(
                code="auth_error",
                message="Authentication failed. Check your Reverb API token.",
            )
        case 404:
            error = ErrorInfo(
                code="not_found",
                message="Resource not found.",
            )
        case 422:
            details = _extract_validation_details(response)
            error = ErrorInfo(
                code="validation_error",
                message="Validation failed.",
                details=details,
            )
        case 429:
            error = ErrorInfo(
                code="rate_limited",
                message="Rate limit exceeded. Retries exhausted.",
            )
        case status if status >= HTTP_SERVER_ERROR:
            error = ErrorInfo(
                code="server_error",
                message=f"Reverb server error ({status}).",
            )
        case _:
            error = ErrorInfo(
                code="unknown_error",
                message=f"Unexpected HTTP {response.status_code}.",
            )
    return ToolResult(success=False, data={}, error=error)


def _extract_validation_details(response: requests.Response) -> str:
    """Pull field-level error messages from a 422 response body."""
    try:
        body = response.json()
        errors = body.get("errors", {})
        return json.dumps(errors) if errors else str(body)
    except (ValueError, AttributeError):
        return "Could not parse validation error details."
