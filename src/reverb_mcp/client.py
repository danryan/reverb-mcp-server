from __future__ import annotations

import logging
from typing import Any

import requests

from reverb_mcp import config
from reverb_mcp.exceptions import (
    ReverbAPIError,
    ReverbAuthError,
    ReverbRateLimitError,
    ReverbValidationError,
)
from reverb_mcp.utils.rate_limiter import retry_with_backoff

logger = logging.getLogger(__name__)

_HTTP_SERVER_ERROR = 500


class ReverbClient:
    """HTTP client wrapping requests.Session for the Reverb API."""

    def __init__(self) -> None:
        self.base_url = config.BASE_URL
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Bearer {config.REVERB_API_TOKEN}",
                "Content-Type": "application/hal+json",
                "Accept": "application/hal+json",
                "Accept-Version": "3.0",
            }
        )

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send a GET request."""
        return self._request("GET", path, params=params)

    def post(self, path: str, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send a POST request."""
        return self._request("POST", path, json_body=json_body)

    def put(self, path: str, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send a PUT request."""
        return self._request("PUT", path, json_body=json_body)

    def delete(self, path: str) -> dict[str, Any]:
        """Send a DELETE request."""
        return self._request("DELETE", path)

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute an HTTP request with retry and error handling."""
        url = self._resolve_url(path)

        def do_request() -> requests.Response:
            return self._session.request(
                method, url, params=params, json=json_body, allow_redirects=False, timeout=(5, 30)
            )

        try:
            response = retry_with_backoff(do_request)
        except requests.RequestException as exc:
            raise ReverbAPIError("Reverb request failed. Verify any write before retrying.") from exc
        self._raise_for_status(response)
        if method != "GET" and not response.content:
            return {}
        return response.json()  # type: ignore[no-any-return]

    def _resolve_url(self, path: str) -> str:
        """Resolve a path to a full URL."""
        if path.startswith(self.base_url + "/"):
            return path
        if not path.startswith("/") or path.startswith("//"):
            raise ReverbAPIError("Reverb link outside the configured API origin.")
        if path.startswith("/api/"):
            # HAL links include /api/ prefix — strip and re-add base_url
            return f"{self.base_url}{path[4:]}"
        return f"{self.base_url}{path}"

    def _raise_for_status(self, response: requests.Response) -> None:
        """Raise the appropriate exception for non-2xx responses."""
        if response.status_code in range(200, 300):
            return
        status = response.status_code
        match status:
            case 401:
                raise ReverbAuthError("Authentication failed. Check your Reverb API token.")
            case 422:
                details = self._parse_validation_errors(response)
                raise ReverbValidationError("Validation failed.", details=details)
            case 429:
                raise ReverbRateLimitError("Rate limit exceeded. Retries exhausted.")
            case s if s >= _HTTP_SERVER_ERROR:
                raise ReverbAPIError(f"Reverb server error ({status}).")
            case _:
                raise ReverbAPIError(f"Unexpected HTTP {status}.")

    @staticmethod
    def _parse_validation_errors(response: requests.Response) -> dict[str, object]:
        """Extract field-level errors from a 422 response."""
        try:
            body = response.json()
            return {"errors": body.get("errors", {})}
        except (ValueError, AttributeError):
            return {"errors": "Could not parse validation error details."}
