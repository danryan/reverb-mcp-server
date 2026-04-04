# Test Gaps Fix - Design Spec

**Date:** 2026-04-03
**Branch:** `claude/fix-test-gaps`

## Summary

Fix the four categories of test gaps identified in the test quality assessment:

1. DRY violation in conftest.py
2. Missing tests in test_listings.py
3. Shallow tests in test_server.py
4. Unreachable branch uncovered in test_resources.py

Single branch, single PR. All test infrastructure - no production code changes.

---

## Section 1: conftest.py refactor

**Goal:** Eliminate the `mock_client` fixture and `_load_fixture` helper that are duplicated across 6 test files.

**Changes to `tests/conftest.py`:**

- Add `mock_client` fixture returning `MagicMock()`
- Keep existing `_load_fixture` helper and 3 existing JSON fixtures
- Add fixture wrappers for all remaining JSON files:
  - `search_listings_response` - loads `search_listings.json`
  - `price_guide_response` - loads `price_guide.json`
  - `categories_response` - loads `categories.json`
  - `conditions_response` - loads `conditions.json`
  - `currencies_response` - loads `currencies.json`
  - `shipping_regions_response` - loads `shipping_regions.json`

**Files to strip local duplicates from:**

- `tests/tools/test_listings.py` - remove `mock_client`, `_load_fixture`, `listing_data` fixture; rename all uses of `listing_data` to `listing_response` (the conftest fixture name)
- `tests/tools/test_orders.py` - remove `mock_client`, `_load_fixture`, local `order_response`
- `tests/tools/test_pricing.py` - remove `mock_client`, `_load_fixture`, local fixtures
- `tests/tools/test_shop.py` - remove `mock_client`, `_load_fixture`
- `tests/tools/test_negotiations.py` - remove `mock_client` if present
- `tests/tools/test_payments.py` - remove `mock_client` if present
- `tests/tools/test_reference.py` - remove `mock_client`, `_load_fixture`
- `tests/unit/test_resources.py` - remove `mock_client`, `_load_fixture`
- `tests/unit/test_client.py` - remove `mock_client` if present
- `tests/unit/test_errors.py` - remove `mock_client` if present

No behavior change. Pure refactor.

---

## Section 2: test_listings.py gaps

**New test classes:**

### `TestUpdateListingImages`

- `test_success` - mock `client.put`, assert `success=True`, verify `photos` list in payload
- `test_override_position_in_payload` - pass `photo_upload_method="override_position"`, verify it appears in payload
- `test_missing_listing_id` - `listing_id=0`, assert `success=False`
- `test_empty_photos` - `photos=[]`, assert `success=False`, error names "photos"
- `test_api_error` - `client.put` raises `ReverbMCPError`, assert `success=False`

### `TestCreateSale`

- `test_success_with_percentage` - pass `percentage=10`, assert `success=True`, verify payload contains `percentage`
- `test_success_with_sale_price` - pass `sale_price="999.00"`, assert `success=True`
- `test_missing_listing_id` - `listing_id=0`, assert `success=False`
- `test_api_error` - `client.post` raises `ReverbMCPError`, assert `success=False`

**Additions to existing classes:**

- `TestBumpListing.test_missing_listing_id` - `listing_id=0`, assert `success=False`
- `TestBumpListing.test_api_error` - `client.post` raises `ReverbMCPError`, assert `success=False`
- `TestUpdateListing.test_api_error` - `client.put` raises `ReverbMCPError`, assert `success=False`

---

## Section 3: test_server.py

**Approach:** For each tool group, pick one representative handler. Patch `reverb_mcp.server._get_client` to
return a `MagicMock`, patch the underlying module function, call the server-level function directly, assert
JSON output and that the underlying function was called.

**New test class: `TestToolHandlers`**

One test per tool group (7 tests total):

| Test | Server fn | Patches |
|---|---|---|
| `test_get_categories_calls_through` | `get_categories()` | `reference.get_categories` |
| `test_search_listings_calls_through` | `search_listings(query="test")` | `pricing.search_listings` |
| `test_create_listing_calls_through` | `create_listing(make="Roland", model="Juno-106", condition_uuid="abc", price_amount="100", price_currency="USD")` | `listings.create_listing` |
| `test_get_orders_calls_through` | `get_orders()` | `orders.get_orders` |
| `test_get_negotiations_calls_through` | `get_negotiations()` | `negotiations.get_negotiations` |
| `test_get_shop_calls_through` | `get_shop()` | `shop.get_shop` |
| `test_get_payouts_calls_through` | `get_payouts()` | `payments.get_payouts` |

Each test asserts:

1. `json.loads(result)` does not raise (output is valid JSON)
2. The patched underlying function was called once

---

## Section 4: test_resources.py

**New test: `TestReadResourceUnknownHandler`**

- `test_unknown_handler_raises` - temporarily patch `reverb_mcp.resources.provider._RESOURCE_HANDLERS` to map a
  valid URI to an unrecognized handler string (e.g., `"bogus_handler"`), then call `read_resource` with that
  URI, assert `ValueError` with message matching "Unknown resource handler"

---

## Acceptance Criteria

- `uv run pytest -m "not integration"` passes with coverage >= 83% (should improve)
- No `mock_client` or `_load_fixture` defined outside `tests/conftest.py`
- All new tests are typed with `-> None`
- `uv run ruff check .` and `uv run mypy src/` pass clean
