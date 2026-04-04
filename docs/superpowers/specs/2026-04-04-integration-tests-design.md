# Design: E2E Integration Tests

**Date:** 2026-04-04
**Status:** Approved

## Context

The project has ~140 unit tests that mock `ReverbClient` but zero integration tests. The `integration` pytest marker is defined but unused. This design covers read-only e2e integration tests that call tools through the `FastMCP.call_tool()` interface against the real Reverb sandbox API.

The goal is to verify that tools behave correctly end-to-end: filters filter, invariants hold, known data is present. Not just that plumbing returns a response.

Lifecycle tests (mutating tools) are tracked in danryan/reverb-mcp-server#16.

## Decisions

- **In-process via `FastMCP.call_tool()`** - `mcp.call_tool(name, args)` is async, goes through full tool dispatch (name lookup, schema, handler, client, API), no subprocess needed
- **One file per tool module** - mirrors existing `tests/tools/` structure; WET over DRY
- **Function-scoped `mcp_client` fixture** - patches `_client` with a fresh `ReverbClient` per test; avoids shared TTL cache state between tests
- **Session-scoped `known_listing_id` fixture** - creates a draft listing once at session start, yields its id, deletes at teardown; used by listing tests that need a real listing id
- **Fail hard on missing `REVERB_API_TOKEN`** - raise `RuntimeError` in `pytest_configure` before any test runs
- **Skip (not fail) on missing `TEST_ORDER_ID` / `TEST_PAYOUT_ID`** - sandbox orders and payouts require manual setup via a second buyer account; tests using these ids skip with a clear message

## Architecture

```text
test function
    -> await mcp_client.call_tool("tool_name", args)
        -> FastMCP tool dispatch
            -> server handler (json.dumps wrapper)
                -> tool module function
                    -> ReverbClient (real, sandbox)
                        -> sandbox.reverb.com
    -> json.loads(result[0].text)
    -> behavioral assertions
```

## File Structure

```text
tests/
└── integration/
    ├── __init__.py
    ├── conftest.py
    ├── test_reference.py
    ├── test_pricing.py
    ├── test_listings.py
    ├── test_orders.py
    ├── test_negotiations.py
    ├── test_shop.py
    └── test_payments.py
```

## conftest.py

```python
from __future__ import annotations

import os
import pytest
import reverb_mcp.server as server_module
from reverb_mcp.client import ReverbClient
from reverb_mcp.tools import listings


def pytest_configure(config: pytest.Config) -> None:
    if not os.environ.get("REVERB_API_TOKEN"):
        raise RuntimeError("REVERB_API_TOKEN must be set to run integration tests")


@pytest.fixture
async def mcp_client():
    server_module._client = ReverbClient()
    yield server_module.mcp
    server_module._client = None


@pytest.fixture(scope="session")
def known_listing_id() -> str:
    client = ReverbClient()
    result = listings.create_listing(
        client,
        make="Test",
        model="Integration Fixture",
        condition_uuid="df268ad1-c462-4ba6-b6db-e007e23922ea",  # Excellent
        price_amount="999.00",
        price_currency="USD",
    )
    listing_id = str(result["data"]["id"])
    yield listing_id
    listings.delete_draft(client, listing_id=listing_id)


@pytest.fixture
def order_id() -> str:
    oid = os.environ.get("TEST_ORDER_ID")
    if not oid:
        pytest.skip("TEST_ORDER_ID not set - no sandbox order available")
    return oid


@pytest.fixture
def payout_id() -> str:
    pid = os.environ.get("TEST_PAYOUT_ID")
    if not pid:
        pytest.skip("TEST_PAYOUT_ID not set - no sandbox payout available")
    return pid
```

## Tests Per File

### test_reference.py

- `get_categories` - non-empty list, every item has `uuid` and `name`
- `get_listing_conditions` - all 10 known UUIDs present (from AGENTS.md condition table)
- `get_shipping_regions` - non-empty list, every region has `name`
- `get_currencies` - non-empty list, every currency has `code`

### test_pricing.py

- `search_listings(query="Roland")` - non-empty results, every listing has title and parseable price
- `search_listings(query="Roland", price_max=500)` - every result has `float(price.amount) <= 500`
- `search_listings(query="Roland", sort="price_asc")` - prices non-decreasing across results
- `search_sold_listings(query="Roland")` - every result has `state.slug == "sold"`
- `get_price_guide(query="Roland Juno")` - `price_high >= price_med >= price_low`, all positive
- `find_deals(query="Roland", min_discount_pct=15)` - every result has `discount_pct >= 15` and `estimated_profit > 0`
- `find_deals(query="Roland", max_price=500)` - every result has `float(price.amount) <= 500`
- `find_deals` results ordered by `estimated_profit` descending

### test_listings.py

- `find_my_listings()` - returns a list (empty is acceptable)
- `find_my_listings(state="live")` - every result has `state.slug == "live"`
- `find_my_listings(state="draft")` - every result has `state.slug == "draft"`
- `get_listing(listing_id=known_listing_id)` - returned listing `id` matches requested id

### test_orders.py

- `get_orders()` - returns a list
- `get_orders(updated_start_date="2020-01-01")` - every result has `updated_at >= "2020-01-01"`
- `get_orders_awaiting_shipment()` - returns a list
- `get_order(order_id=order_id)` - returned order `id` matches; skips if `TEST_ORDER_ID` unset

### test_negotiations.py

- `get_negotiations()` - returns a list (empty is acceptable)

### test_shop.py

- `get_shop()` - result has non-empty `name` and `slug`
- `get_vacation_status()` - result has a boolean vacation field
- `get_messages()` - returns a list
- `get_messages(unread_only=True)` - every result has `read == False`
- `get_feedback_received()` - returns a list
- `get_feedback_sent()` - returns a list

### test_payments.py

- `get_payouts()` - returns a list
- `get_payouts(created_start_date="2020-01-01", created_end_date="2030-01-01")` - every payout has `created_at` within range
- `get_payout_line_items(payout_id=payout_id)` - returns a list; skips if `TEST_PAYOUT_ID` unset
- `get_order_payments(order_id=order_id)` - returns a list; skips if `TEST_ORDER_ID` unset

## .env.example additions

```env
# Optional: set to enable order/payout integration tests
# Requires sandbox orders created via a separate buyer account
TEST_ORDER_ID=
TEST_PAYOUT_ID=
```

## Verification

```bash
# Run integration tests against sandbox
uv run pytest tests/integration/ -m integration -v

# Confirm unit tests unaffected
uv run pytest -m "not integration"

# Confirm skip behavior without optional vars
unset TEST_ORDER_ID TEST_PAYOUT_ID
uv run pytest tests/integration/test_orders.py tests/integration/test_payments.py -v

# Confirm hard fail without token
unset REVERB_API_TOKEN
uv run pytest tests/integration/ -v
```
