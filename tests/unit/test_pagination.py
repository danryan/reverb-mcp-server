from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

from reverb_mcp.utils.pagination import paginate_all


class TestPaginateAll:
    """Tests for paginate_all."""

    def _make_client(self, pages: list[dict[str, Any]]) -> MagicMock:
        """Create a mock client that returns pages sequentially."""
        client = MagicMock()
        client.get = MagicMock(side_effect=pages)
        return client

    def test_single_page_no_next_link(self) -> None:
        page = {
            "listings": [{"id": 1}, {"id": 2}],
            "_links": {},
        }
        client = self._make_client([page])
        result = paginate_all(client, "/listings", params={}, result_key="listings")
        assert result == [{"id": 1}, {"id": 2}]
        client.get.assert_called_once()

    def test_multi_page(self) -> None:
        page1 = {
            "listings": [{"id": 1}],
            "_links": {"next": {"href": "/api/listings?page=2"}},
        }
        page2 = {
            "listings": [{"id": 2}],
            "_links": {"next": {"href": "/api/listings?page=3"}},
        }
        page3 = {
            "listings": [{"id": 3}],
            "_links": {},
        }
        client = self._make_client([page1, page2, page3])
        result = paginate_all(client, "/listings", params={}, result_key="listings")
        assert result == [{"id": 1}, {"id": 2}, {"id": 3}]
        assert client.get.call_count == 3

    def test_empty_result_key(self) -> None:
        page = {
            "items": [],
            "_links": {},
        }
        client = self._make_client([page])
        result = paginate_all(client, "/items", params={}, result_key="items")
        assert result == []

    def test_passes_params_on_first_call(self) -> None:
        page = {
            "listings": [{"id": 1}],
            "_links": {},
        }
        client = self._make_client([page])
        paginate_all(client, "/listings", params={"state": "sold"}, result_key="listings")
        client.get.assert_called_once_with("/listings", params={"state": "sold"})

    def test_subsequent_pages_use_href(self) -> None:
        page1 = {
            "listings": [{"id": 1}],
            "_links": {"next": {"href": "/api/listings?page=2&state=sold"}},
        }
        page2 = {
            "listings": [{"id": 2}],
            "_links": {},
        }
        client = self._make_client([page1, page2])
        paginate_all(client, "/listings", params={"state": "sold"}, result_key="listings")
        # Second call uses the full href, no separate params
        second_call = client.get.call_args_list[1]
        assert second_call[0][0] == "/api/listings?page=2&state=sold"

    def test_max_items_stops_accumulation(self) -> None:
        page1 = {
            "listings": [{"id": 1}, {"id": 2}, {"id": 3}],
            "_links": {"next": {"href": "/api/listings?page=2"}},
        }
        page2 = {
            "listings": [{"id": 4}, {"id": 5}],
            "_links": {},
        }
        client = self._make_client([page1, page2])
        result = paginate_all(client, "/listings", params={}, result_key="listings", max_items=4)
        assert len(result) == 4
        assert result == [{"id": 1}, {"id": 2}, {"id": 3}, {"id": 4}]

    def test_max_items_none_fetches_all(self) -> None:
        page1 = {
            "listings": [{"id": 1}],
            "_links": {"next": {"href": "/api/listings?page=2"}},
        }
        page2 = {
            "listings": [{"id": 2}],
            "_links": {},
        }
        client = self._make_client([page1, page2])
        result = paginate_all(client, "/listings", params={}, result_key="listings", max_items=None)
        assert result == [{"id": 1}, {"id": 2}]

    def test_max_items_larger_than_total_returns_all(self) -> None:
        page = {
            "listings": [{"id": 1}, {"id": 2}],
            "_links": {},
        }
        client = self._make_client([page])
        result = paginate_all(client, "/listings", params={}, result_key="listings", max_items=999)
        assert result == [{"id": 1}, {"id": 2}]
