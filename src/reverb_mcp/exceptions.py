from __future__ import annotations


class ReverbMCPError(Exception):
    """Base exception for the reverb-mcp-server."""

    def __init__(self, message: str, details: dict[str, object] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ReverbAPIError(ReverbMCPError):
    """Raised on unexpected API response."""


class ReverbAuthError(ReverbMCPError):
    """Raised on 401 — token invalid or missing."""


class ReverbRateLimitError(ReverbMCPError):
    """Raised when rate limit retries are exhausted."""


class ReverbValidationError(ReverbMCPError):
    """Raised on 422 — field-level validation failure."""
