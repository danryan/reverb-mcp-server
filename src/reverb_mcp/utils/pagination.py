from __future__ import annotations

from typing import Any, Protocol


class HTTPClient(Protocol):
    """Structural type for an HTTP client with a get method."""

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]: ...


def paginate_all(
    client: HTTPClient,
    path: str,
    *,
    params: dict[str, Any],
    result_key: str,
    max_items: int | None = None,
) -> list[dict[str, Any]]:
    """Fetch all pages of a paginated Reverb API endpoint.

    Follows HAL-style ``_links.next.href`` until no more pages exist or
    *max_items* items have been collected. Pass ``max_items=None`` (default)
    to fetch all pages with no cap.
    """
    response = client.get(path, params=params)
    items: list[dict[str, Any]] = list(response.get(result_key, []))

    while _has_next(response) and (max_items is None or len(items) < max_items):
        next_href = response["_links"]["next"]["href"]
        response = client.get(next_href)
        items.extend(response.get(result_key, []))

    if max_items is not None:
        items = items[:max_items]

    return items


def _has_next(response: dict[str, Any]) -> bool:
    """Check if the response has a next page link."""
    links = response.get("_links", {})
    return "next" in links and "href" in links["next"]
