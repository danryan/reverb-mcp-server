# Fix Test Gaps Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix four categories of test gaps: DRY conftest duplication, missing listing tests, shallow server tests, and uncovered resource branch.

**Architecture:** Pure test infrastructure work - no production code changes. Tasks are ordered so conftest.py is fixed first (Task 1) since all later tasks depend on the centralized fixtures. Tasks 2-4 are independent of each other.

**Tech Stack:** pytest, pytest-mock, unittest.mock; uv for running tests; ruff for linting; mypy for type checking.

---

## Task 1: Centralize fixtures in conftest.py

**Files:**

- Modify: `tests/conftest.py`
- Modify: `tests/tools/test_listings.py`
- Modify: `tests/tools/test_orders.py`
- Modify: `tests/tools/test_pricing.py`
- Modify: `tests/tools/test_shop.py`
- Modify: `tests/tools/test_negotiations.py`
- Modify: `tests/tools/test_payments.py`
- Modify: `tests/tools/test_reference.py`
- Modify: `tests/unit/test_resources.py`

- [ ] **Step 1: Update tests/conftest.py**

Replace the entire file with:

```python
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from dotenv import load_dotenv

load_dotenv()

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _load_fixture(name: str) -> dict[str, Any]:
    """Load a JSON fixture file by name."""
    with (FIXTURES_DIR / name).open() as f:
        return json.load(f)  # type: ignore[no-any-return]


@pytest.fixture
def mock_client() -> MagicMock:
    """Shared mock HTTP client for all tool tests."""
    return MagicMock()


@pytest.fixture
def listing_response() -> dict[str, Any]:
    """Load tests/fixtures/listing.json."""
    return _load_fixture("listing.json")


@pytest.fixture
def order_response() -> dict[str, Any]:
    """Load tests/fixtures/order.json."""
    return _load_fixture("order.json")


@pytest.fixture
def sold_listings_response() -> dict[str, Any]:
    """Load tests/fixtures/sold_listings.json."""
    return _load_fixture("sold_listings.json")


@pytest.fixture
def search_listings_response() -> dict[str, Any]:
    """Load tests/fixtures/search_listings.json."""
    return _load_fixture("search_listings.json")


@pytest.fixture
def price_guide_response() -> dict[str, Any]:
    """Load tests/fixtures/price_guide.json."""
    return _load_fixture("price_guide.json")


@pytest.fixture
def categories_response() -> dict[str, Any]:
    """Load tests/fixtures/categories.json."""
    return _load_fixture("categories.json")


@pytest.fixture
def conditions_response() -> dict[str, Any]:
    """Load tests/fixtures/conditions.json."""
    return _load_fixture("conditions.json")


@pytest.fixture
def currencies_response() -> dict[str, Any]:
    """Load tests/fixtures/currencies.json."""
    return _load_fixture("currencies.json")


@pytest.fixture
def shipping_regions_response() -> dict[str, Any]:
    """Load tests/fixtures/shipping_regions.json."""
    return _load_fixture("shipping_regions.json")
```

- [ ] **Step 2: Strip duplicates from tests/tools/test_listings.py**

Remove lines 1-27 (the `from __future__` through the `listing_data` fixture) and replace with:

```python
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from reverb_mcp.exceptions import ReverbValidationError
```

Then rename every use of `listing_data` to `listing_response` in the file. The fixture `listing_data` appears in three function signatures - replace each with `listing_response`. The `...` below means keep the existing method body unchanged:

```python
class TestUpdateListing:
    def test_success(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        mock_client.put.return_value = listing_response
        ...

class TestPublishListing:
    def test_success(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        mock_client.put.return_value = listing_response
        ...

class TestGetListing:
    def test_success(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        mock_client.get.return_value = listing_response
        ...
```

- [ ] **Step 3: Strip duplicates from tests/tools/test_orders.py**

Remove lines 3-27 (the `json`/`Path`/`Any` imports, `FIXTURES_DIR`, `_load_fixture`, `mock_client`, and `order_data` fixtures). Replace the top of the file with:

```python
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from reverb_mcp.exceptions import ReverbAPIError
```

Then rename `order_data` to `order_response` in the `TestGetOrder.test_success` signature.

- [ ] **Step 4: Strip duplicates from tests/tools/test_pricing.py**

Remove lines 3-45 (the `json`/`Path`/`Any` imports, `FIXTURES_DIR`, `_load_fixture`, `mock_client`, `search_listings_data`, `sold_listings_data`, `price_guide_data` fixtures - but keep the `clear_pricing_cache` autouse fixture). Replace the removed section with:

```python
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from reverb_mcp.exceptions import ReverbAPIError
```

Then rename fixture parameters throughout the file:

- `search_listings_data` -> `search_listings_response`
- `sold_listings_data` -> `sold_listings_response` (but this fixture was already in conftest as `sold_listings_response`)
- `price_guide_data` -> `price_guide_response`

- [ ] **Step 5: Strip duplicates from tests/tools/test_shop.py**

Remove lines 3-12 (the `mock_client` fixture only - no `_load_fixture` present). Replace the top with:

```python
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from reverb_mcp.exceptions import ReverbAPIError
```

- [ ] **Step 6: Strip duplicates from tests/tools/test_negotiations.py**

Remove lines 3-12 (the `mock_client` fixture). Replace the top with:

```python
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from reverb_mcp.exceptions import ReverbAPIError
```

- [ ] **Step 7: Strip duplicates from tests/tools/test_payments.py**

Remove lines 3-12 (the `mock_client` fixture). Replace the top with:

```python
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from reverb_mcp.exceptions import ReverbAPIError
```

- [ ] **Step 8: Strip duplicates from tests/tools/test_reference.py**

Remove lines 3-49 (the `json`/`Path`/`Any` imports, `FIXTURES_DIR`, `_load_fixture`, `mock_client`, `categories_data`, `conditions_data`, `shipping_regions_data`, `currencies_data` fixtures - but keep the `_clear_cache` autouse fixture). Replace the removed section with:

```python
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest
```

Then rename fixture parameters throughout the file:

- `categories_data` -> `categories_response`
- `conditions_data` -> `conditions_response`
- `shipping_regions_data` -> `shipping_regions_response`
- `currencies_data` -> `currencies_response`

- [ ] **Step 9: Strip duplicates from tests/unit/test_resources.py**

Remove lines 3-20 (the `json`/`Path`/`Any` imports, `FIXTURES_DIR`, `_load_fixture`, `mock_client` fixture). Replace with:

```python
from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import pytest
```

Note: keep `import json` since it's used in the test bodies. The fixture data is loaded inline using `_load_fixture` from conftest - but wait, `_load_fixture` in conftest is a module-level function, not a fixture. The test bodies call `_load_fixture(...)` directly. Since `_load_fixture` is defined at module level in conftest.py (not as a `@pytest.fixture`), it is NOT automatically available in test files. Those test files will need to either import it or switch to using the fixture objects.

The cleanest approach: switch `test_resources.py` to use the centralized fixtures (`categories_response`, `conditions_response`, `shipping_regions_response`) as fixture parameters instead of calling `_load_fixture` inline.

Updated `TestReadReferenceResources`:

```python
class TestReadReferenceResources:
    """Tests for reading cached reference resources."""

    def test_read_conditions(self, mock_client: MagicMock, conditions_response: dict[str, Any]) -> None:
        mock_client.get.return_value = conditions_response

        from reverb_mcp.resources.provider import read_resource

        content = read_resource("reverb://reference/conditions", mock_client)
        parsed = json.loads(content)
        assert "conditions" in parsed

    def test_read_categories(self, mock_client: MagicMock, categories_response: dict[str, Any]) -> None:
        mock_client.get.return_value = categories_response

        from reverb_mcp.resources.provider import read_resource

        content = read_resource("reverb://reference/categories", mock_client)
        parsed = json.loads(content)
        assert "categories" in parsed

    def test_read_shipping_regions(self, mock_client: MagicMock, shipping_regions_response: dict[str, Any]) -> None:
        mock_client.get.return_value = shipping_regions_response

        from reverb_mcp.resources.provider import read_resource

        content = read_resource("reverb://reference/shipping-regions", mock_client)
        parsed = json.loads(content)
        assert "shipping_regions" in parsed

    def test_unknown_uri_raises(self, mock_client: MagicMock) -> None:
        from reverb_mcp.resources.provider import read_resource

        with pytest.raises(ValueError, match="Unknown resource"):
            read_resource("reverb://unknown/thing", mock_client)
```

- [ ] **Step 10: Run tests to confirm no regressions**

```bash
cd /opt/code/github.com/danryan/reverb-mcp-server
uv run pytest -m "not integration" --tb=short -q
```

Expected: all 180 tests pass, coverage >= 83%.

- [ ] **Step 11: Run lint and type checks**

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src/
```

Expected: no errors.

- [ ] **Step 12: Commit**

```bash
git add tests/conftest.py tests/tools/test_listings.py tests/tools/test_orders.py \
    tests/tools/test_pricing.py tests/tools/test_shop.py tests/tools/test_negotiations.py \
    tests/tools/test_payments.py tests/tools/test_reference.py tests/unit/test_resources.py
git commit -m "refactor(tests): centralize mock_client and fixture helpers in conftest"
```

---

## Task 2: Add missing tests to test_listings.py

**Files:**

- Modify: `tests/tools/test_listings.py`

- [ ] **Step 1: Add TestUpdateListingImages class**

Append to `tests/tools/test_listings.py`:

```python
class TestUpdateListingImages:
    """Tests for update_listing_images tool."""

    def test_success(self, mock_client: MagicMock) -> None:
        mock_client.put.return_value = {"id": 12345}

        from reverb_mcp.tools.listings import update_listing_images

        result = update_listing_images(
            mock_client,
            listing_id=12345,
            photos=["https://example.com/img1.jpg", "https://example.com/img2.jpg"],
        )
        assert result["success"] is True
        payload = mock_client.put.call_args[1]["json_body"]
        assert payload["photos"] == ["https://example.com/img1.jpg", "https://example.com/img2.jpg"]

    def test_override_position_in_payload(self, mock_client: MagicMock) -> None:
        mock_client.put.return_value = {"id": 12345}

        from reverb_mcp.tools.listings import update_listing_images

        update_listing_images(
            mock_client,
            listing_id=12345,
            photos=["https://example.com/img1.jpg"],
            photo_upload_method="override_position",
        )
        payload = mock_client.put.call_args[1]["json_body"]
        assert payload["photo_upload_method"] == "override_position"

    def test_missing_listing_id(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import update_listing_images

        result = update_listing_images(
            mock_client,
            listing_id=0,
            photos=["https://example.com/img1.jpg"],
        )
        assert result["success"] is False
        assert "listing_id" in result["error"]["message"].lower()

    def test_empty_photos(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import update_listing_images

        result = update_listing_images(mock_client, listing_id=12345, photos=[])
        assert result["success"] is False
        assert "photos" in result["error"]["message"].lower()

    def test_api_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbMCPError
        from reverb_mcp.tools.listings import update_listing_images

        mock_client.put.side_effect = ReverbMCPError("Error")
        result = update_listing_images(
            mock_client,
            listing_id=12345,
            photos=["https://example.com/img1.jpg"],
        )
        assert result["success"] is False
```

- [ ] **Step 2: Add TestCreateSale class**

Append to `tests/tools/test_listings.py`:

```python
class TestCreateSale:
    """Tests for create_sale tool."""

    def test_success_with_percentage(self, mock_client: MagicMock) -> None:
        mock_client.post.return_value = {"id": 99}

        from reverb_mcp.tools.listings import create_sale

        result = create_sale(mock_client, listing_id=12345, percentage=10)
        assert result["success"] is True
        payload = mock_client.post.call_args[1]["json_body"]
        assert payload["percentage"] == 10

    def test_success_with_sale_price(self, mock_client: MagicMock) -> None:
        mock_client.post.return_value = {"id": 99}

        from reverb_mcp.tools.listings import create_sale

        result = create_sale(mock_client, listing_id=12345, sale_price="999.00")
        assert result["success"] is True
        payload = mock_client.post.call_args[1]["json_body"]
        assert payload["sale_price"] == "999.00"

    def test_missing_listing_id(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import create_sale

        result = create_sale(mock_client, listing_id=0)
        assert result["success"] is False
        assert "listing_id" in result["error"]["message"].lower()

    def test_api_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbMCPError
        from reverb_mcp.tools.listings import create_sale

        mock_client.post.side_effect = ReverbMCPError("Error")
        result = create_sale(mock_client, listing_id=12345, percentage=10)
        assert result["success"] is False
```

- [ ] **Step 3: Add missing cases to TestBumpListing**

Add two methods to the existing `TestBumpListing` class:

```python
    def test_missing_listing_id(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import bump_listing

        result = bump_listing(mock_client, listing_id=0)
        assert result["success"] is False
        assert "listing_id" in result["error"]["message"].lower()

    def test_api_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbMCPError
        from reverb_mcp.tools.listings import bump_listing

        mock_client.post.side_effect = ReverbMCPError("Error")
        result = bump_listing(mock_client, listing_id=12345)
        assert result["success"] is False
```

- [ ] **Step 4: Add missing case to TestUpdateListing**

Add one method to the existing `TestUpdateListing` class:

```python
    def test_api_error(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbMCPError
        from reverb_mcp.tools.listings import update_listing

        mock_client.put.side_effect = ReverbMCPError("Error")
        result = update_listing(mock_client, listing_id=12345, price_amount="999.00", price_currency="USD")
        assert result["success"] is False
```

- [ ] **Step 5: Run tests to verify new tests pass**

```bash
cd /opt/code/github.com/danryan/reverb-mcp-server
uv run pytest tests/tools/test_listings.py -v --tb=short
```

Expected: all tests pass including the new ones.

- [ ] **Step 6: Run full suite to confirm no regressions**

```bash
uv run pytest -m "not integration" --tb=short -q
```

Expected: all tests pass, coverage increases from 62% on listings.py.

- [ ] **Step 7: Commit**

```bash
git add tests/tools/test_listings.py
git commit -m "test(listings): add missing tests for update_listing_images, create_sale, bump, update"
```

---

## Task 3: Add tool handler tests to test_server.py

**Files:**

- Modify: `tests/unit/test_server.py`

- [ ] **Step 1: Write failing tests first**

First add these imports at the top of `tests/unit/test_server.py` if not already present:

```python
import json
from unittest.mock import MagicMock, patch
```

Then append a new `TestToolHandlers` class to `tests/unit/test_server.py`:

```python
class TestToolHandlers:
    """Verify server handler functions call through to tool modules and return JSON."""

    def test_get_categories_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"categories": []}, "error": None}
        with patch("reverb_mcp.server._get_client", return_value=MagicMock()):
            with patch("reverb_mcp.server.reference.get_categories", return_value=mock_result) as mock_fn:
                import reverb_mcp.server as server_module

                result = server_module.get_categories()
                assert json.loads(result)["success"] is True
                mock_fn.assert_called_once()

    def test_search_listings_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"listings": [], "total": 0}, "error": None}
        with patch("reverb_mcp.server._get_client", return_value=MagicMock()):
            with patch("reverb_mcp.server.pricing.search_listings", return_value=mock_result) as mock_fn:
                import reverb_mcp.server as server_module

                result = server_module.search_listings(query="test")
                assert json.loads(result)["success"] is True
                mock_fn.assert_called_once()

    def test_create_listing_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"id": 1}, "error": None}
        with patch("reverb_mcp.server._get_client", return_value=MagicMock()):
            with patch("reverb_mcp.server.listings.create_listing", return_value=mock_result) as mock_fn:
                import reverb_mcp.server as server_module

                result = server_module.create_listing(
                    make="Roland",
                    model="Juno-106",
                    condition_uuid="abc",
                    price_amount="100",
                    price_currency="USD",
                )
                assert json.loads(result)["success"] is True
                mock_fn.assert_called_once()

    def test_get_orders_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"orders": []}, "error": None}
        with patch("reverb_mcp.server._get_client", return_value=MagicMock()):
            with patch("reverb_mcp.server.orders.get_orders", return_value=mock_result) as mock_fn:
                import reverb_mcp.server as server_module

                result = server_module.get_orders()
                assert json.loads(result)["success"] is True
                mock_fn.assert_called_once()

    def test_get_negotiations_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"negotiations": []}, "error": None}
        with patch("reverb_mcp.server._get_client", return_value=MagicMock()):
            with patch("reverb_mcp.server.negotiations.get_negotiations", return_value=mock_result) as mock_fn:
                import reverb_mcp.server as server_module

                result = server_module.get_negotiations()
                assert json.loads(result)["success"] is True
                mock_fn.assert_called_once()

    def test_get_shop_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"id": 1}, "error": None}
        with patch("reverb_mcp.server._get_client", return_value=MagicMock()):
            with patch("reverb_mcp.server.shop.get_shop", return_value=mock_result) as mock_fn:
                import reverb_mcp.server as server_module

                result = server_module.get_shop()
                assert json.loads(result)["success"] is True
                mock_fn.assert_called_once()

    def test_get_payouts_calls_through(self) -> None:
        mock_result = {"success": True, "data": {"payouts": []}, "error": None}
        with patch("reverb_mcp.server._get_client", return_value=MagicMock()):
            with patch("reverb_mcp.server.payments.get_payouts", return_value=mock_result) as mock_fn:
                import reverb_mcp.server as server_module

                result = server_module.get_payouts()
                assert json.loads(result)["success"] is True
                mock_fn.assert_called_once()
```

- [ ] **Step 2: Run new tests to verify they pass**

```bash
cd /opt/code/github.com/danryan/reverb-mcp-server
uv run pytest tests/unit/test_server.py -v --tb=short
```

Expected: all 11 tests pass (4 original + 7 new).

- [ ] **Step 3: Run full suite**

```bash
uv run pytest -m "not integration" --tb=short -q
```

Expected: all tests pass, server.py coverage increases from 67%.

- [ ] **Step 4: Commit**

```bash
git add tests/unit/test_server.py
git commit -m "test(server): add handler call-through tests for all tool groups"
```

---

## Task 4: Cover unreachable branch in test_resources.py

**Files:**

- Modify: `tests/unit/test_resources.py`

- [ ] **Step 1: Add TestReadResourceUnknownHandler class**

Append to `tests/unit/test_resources.py`:

```python
class TestReadResourceUnknownHandler:
    """Covers the defensive case _ branch in read_resource."""

    def test_unknown_handler_raises(self, mock_client: MagicMock) -> None:
        from unittest.mock import patch

        from reverb_mcp.resources.provider import read_resource

        patched_handlers = {
            "reverb://shop/profile": "bogus_handler",
        }
        with patch("reverb_mcp.resources.provider._RESOURCE_HANDLERS", patched_handlers):
            with pytest.raises(ValueError, match="Unknown resource handler"):
                read_resource("reverb://shop/profile", mock_client)
```

- [ ] **Step 2: Run new test to verify it passes**

```bash
cd /opt/code/github.com/danryan/reverb-mcp-server
uv run pytest tests/unit/test_resources.py -v --tb=short
```

Expected: all tests pass including the new one.

- [ ] **Step 3: Run full suite and verify acceptance criteria**

```bash
uv run pytest -m "not integration" --tb=short -q
```

Expected: all tests pass, coverage >= 83%, provider.py hits 100%.

- [ ] **Step 4: Run all checks**

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src/
```

Expected: no errors.

- [ ] **Step 5: Commit**

```bash
git add tests/unit/test_resources.py
git commit -m "test(resources): cover defensive unknown-handler branch in read_resource"
```

---

## Final: Create PR

- [ ] **Step 1: Push branch**

```bash
git push -u origin claude/fix-test-gaps
```

- [ ] **Step 2: Open PR**

```bash
gh pr create \
  --title "test: fix test gaps - conftest DRY, missing listings tests, server handlers, resource branch" \
  --body "$(cat <<'EOF'
## Summary

- Centralize mock_client fixture and _load_fixture helper into tests/conftest.py (was duplicated in 8 test files)
- Add missing tests for update_listing_images, create_sale, bump_listing, and update_listing error cases
- Add call-through tests for server.py tool handlers (one per tool group, 7 new tests)
- Cover defensive case _ branch in resources/provider.py read_resource

## Test plan

- [ ] uv run pytest -m "not integration" passes with coverage >= 83%
- [ ] No mock_client or _load_fixture defined outside tests/conftest.py
- [ ] uv run ruff check . passes clean
- [ ] uv run mypy src/ passes clean

EOF
)"
```
