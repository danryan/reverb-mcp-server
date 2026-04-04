# Integration Tests Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add read-only e2e integration tests that call tools through FastMCP against the real Reverb sandbox API, verifying behavioral correctness (filters filter, invariants hold, known data is present).

**Architecture:** Tests call `await mcp_client.call_tool(name, args)` in-process against the real `FastMCP` server instance with a real `ReverbClient` patched in per test. Each test is `async def`, function-scoped to prevent cache bleed, marked `@pytest.mark.integration`. A session-scoped fixture creates/deletes a known draft listing for listing-specific tests. Order/payout tests skip gracefully if `TEST_ORDER_ID`/`TEST_PAYOUT_ID` env vars are not set.

**Tech Stack:** Python 3.11, pytest, pytest-asyncio, mcp 1.27.0 (FastMCP), uv

---

## File Map

| Action | Path | Purpose |
|---|---|---|
| Modify | `pyproject.toml` | Add `pytest-asyncio` dev dep, set `asyncio_mode = "auto"` |
| Create | `tests/integration/__init__.py` | Package marker |
| Create | `tests/integration/conftest.py` | Token check, `mcp_client` fixture, `known_listing_id`, skip fixtures |
| Create | `tests/integration/test_reference.py` | Reference tool tests |
| Create | `tests/integration/test_pricing.py` | Pricing + find_deals tests |
| Create | `tests/integration/test_listings.py` | Listing retrieval tests |
| Create | `tests/integration/test_orders.py` | Order retrieval tests |
| Create | `tests/integration/test_negotiations.py` | Negotiation retrieval tests |
| Create | `tests/integration/test_shop.py` | Shop/messages/feedback tests |
| Create | `tests/integration/test_payments.py` | Payout/payment tests |
| Modify | `.env.example` | Document `TEST_ORDER_ID`, `TEST_PAYOUT_ID` |

---

## Task 1: Add pytest-asyncio and configure asyncio mode

**Files:**

- Modify: `pyproject.toml`

- [ ] **Step 1: Add pytest-asyncio dev dependency**

```bash
uv add --group dev pytest-asyncio
```

Expected: `uv.lock` updated, `pyproject.toml` now includes `pytest-asyncio` in `[dependency-groups] dev`.

- [ ] **Step 2: Configure asyncio_mode in pyproject.toml**

In `pyproject.toml`, update `[tool.pytest.ini_options]`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
markers = ["integration: hits Reverb sandbox (deselect with '-m not integration')"]
addopts = "--cov=src/reverb_mcp --cov-report=term-missing --cov-fail-under=80"
asyncio_mode = "auto"
```

- [ ] **Step 3: Verify existing unit tests still pass**

```bash
uv run pytest -m "not integration" -q
```

Expected: All tests pass. No errors about asyncio.

- [ ] **Step 4: Commit**

```bash
git add pyproject.toml uv.lock
git commit -m "chore: add pytest-asyncio, set asyncio_mode=auto"
```

---

## Task 2: Create integration test infrastructure

**Files:**

- Create: `tests/integration/__init__.py`
- Create: `tests/integration/conftest.py`

- [ ] **Step 1: Create package marker**

Create `tests/integration/__init__.py` as an empty file.

- [ ] **Step 2: Create conftest.py**

Create `tests/integration/conftest.py`:

```python
from __future__ import annotations

import os

import pytest

import reverb_mcp.server as server_module
from reverb_mcp.client import ReverbClient
from reverb_mcp.tools import listings


def pytest_configure(config: pytest.Config) -> None:
    """Fail hard if sandbox token is missing."""
    # Only enforce during integration test collection, not unit tests
    if not os.environ.get("REVERB_API_TOKEN"):
        raise RuntimeError(
            "REVERB_API_TOKEN must be set to run integration tests. "
            "Set it in .env or export it before running pytest."
        )


@pytest.fixture
def mcp_client() -> object:
    """Patch module-level _client with a real ReverbClient for each test."""
    server_module._client = ReverbClient()
    yield server_module.mcp
    server_module._client = None


@pytest.fixture(scope="session")
def known_listing_id() -> str:
    """Create a draft listing at session start; delete it at session end."""
    client = ReverbClient()
    result = listings.create_listing(
        client,
        make="Test",
        model="Integration Fixture",
        condition_uuid="df268ad1-c462-4ba6-b6db-e007e23922ea",  # Excellent
        price_amount="999.00",
        price_currency="USD",
    )
    assert result["success"], f"Failed to create fixture listing: {result['error']}"
    listing_id = str(result["data"]["id"])
    yield listing_id
    listings.delete_draft(client, listing_id=listing_id)


@pytest.fixture
def order_id() -> str:
    """Skip test if TEST_ORDER_ID is not set in environment."""
    oid = os.environ.get("TEST_ORDER_ID")
    if not oid:
        pytest.skip("TEST_ORDER_ID not set - no sandbox order available")
    return oid


@pytest.fixture
def payout_id() -> str:
    """Skip test if TEST_PAYOUT_ID is not set in environment."""
    pid = os.environ.get("TEST_PAYOUT_ID")
    if not pid:
        pytest.skip("TEST_PAYOUT_ID not set - no sandbox payout available")
    return pid
```

- [ ] **Step 3: Verify conftest raises without token**

```bash
unset REVERB_API_TOKEN
uv run pytest tests/integration/ -q 2>&1 | head -5
```

Expected: `RuntimeError: REVERB_API_TOKEN must be set...` before any test runs.

- [ ] **Step 4: Commit**

```bash
git add tests/integration/__init__.py tests/integration/conftest.py
git commit -m "test: add integration test infrastructure and conftest"
```

---

## Task 3: test_reference.py

**Files:**

- Create: `tests/integration/test_reference.py`

Reference tools (`get_categories`, `get_listing_conditions`, `get_shipping_regions`, `get_currencies`) return lists of fixed data. Behavioral assertions: non-empty, correct fields, known values present.

- [ ] **Step 1: Create test_reference.py**

```python
from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_get_categories(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_categories", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    categories = data["data"]["categories"]
    assert len(categories) > 0
    for cat in categories:
        assert "uuid" in cat, f"Category missing uuid: {cat}"
        assert "name" in cat, f"Category missing name: {cat}"


@pytest.mark.integration
async def test_get_listing_conditions(mcp_client: object) -> None:
    known_uuids = {
        "fbf35668-96a0-4baa-bcde-ab18d6b1b329",  # Non Functioning
        "6a9dfcad-600b-46c8-9e08-ce6e5057921e",  # Poor
        "98777886-76d0-44c8-865e-bb40e669e934",  # Fair
        "f7a3f48c-972a-44c6-b01a-0cd27488d3f6",  # Good
        "ae4d9114-1bd7-4ec5-a4ba-6653af5ac84d",  # Very Good
        "df268ad1-c462-4ba6-b6db-e007e23922ea",  # Excellent
        "ac5b9c1e-dc78-466d-b0b3-7cf712967a48",  # Mint
        "6db7df88-293b-4017-a1c1-cdb5e599fa1a",  # Mint (with inventory)
        "9225283f-60c2-4413-ad18-1f5eba7a856f",  # B-Stock
        "7c3f45de-2ae0-4c81-8400-fdb6b1d74890",  # Brand New
    }
    content, _ = await mcp_client.call_tool("get_listing_conditions", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    conditions = data["data"]["conditions"]
    returned_uuids = {c["uuid"] for c in conditions}
    missing = known_uuids - returned_uuids
    assert not missing, f"Missing expected condition UUIDs: {missing}"


@pytest.mark.integration
async def test_get_shipping_regions(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_shipping_regions", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    regions = data["data"]["shipping_regions"]
    assert len(regions) > 0
    for region in regions:
        assert "name" in region, f"Region missing name: {region}"


@pytest.mark.integration
async def test_get_currencies(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_currencies", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    currencies = data["data"]["currencies"]
    assert len(currencies) > 0
    for currency in currencies:
        assert "code" in currency, f"Currency missing code: {currency}"
```

- [ ] **Step 2: Run against sandbox**

```bash
uv run pytest tests/integration/test_reference.py -m integration -v
```

Expected: 4 tests pass. If a test fails due to an unexpected response key, read the actual response and adjust the field name.

- [ ] **Step 3: Commit**

```bash
git add tests/integration/test_reference.py
git commit -m "test: add reference tool integration tests"
```

---

## Task 4: test_pricing.py

**Files:**

- Create: `tests/integration/test_pricing.py`

Response shapes (from `pricing.py`):

- `search_listings` / `search_sold_listings`: `data = {"listings": [...], "total": N}`. Each listing: `{"id": N, "title": "...", "price": {"amount": "1299.00", "currency": "USD"}, "state": {"slug": "live|sold"}, ...}`
- `get_price_guide`: `data = {"estimated_value": {"price_low": {"amount": "...", ...}, "price_med": {...}, "price_high": {...}}}`
- `find_deals`: `data = {"deals": [...], "total_deals": N, "total_scanned": N, "skipped_thin_market": N}`. Each deal: `{"id": N, "title": "...", "list_price": 500.0, "market_price": 700.0, "discount_pct": 28.6, "est_profit_usd": 145.0, ...}`

- [ ] **Step 1: Create test_pricing.py**

```python
from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_search_listings_returns_results(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("search_listings", {"query": "Roland"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    listings = data["data"]["listings"]
    assert len(listings) > 0
    for listing in listings:
        assert listing["title"], f"Listing missing title: {listing}"
        float(listing["price"]["amount"])  # raises ValueError if not parseable


@pytest.mark.integration
async def test_search_listings_price_max_filter(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool(
        "search_listings", {"query": "guitar", "price_max": "500"}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    for listing in data["data"]["listings"]:
        price = float(listing["price"]["amount"])
        assert price <= 500, f"Listing price {price} exceeds price_max=500: {listing['title']}"


@pytest.mark.integration
async def test_search_listings_sort_price_asc(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool(
        "search_listings", {"query": "synthesizer", "sort": "price_asc"}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    listings = data["data"]["listings"]
    if len(listings) > 1:
        prices = [float(l["price"]["amount"]) for l in listings]
        for i in range(len(prices) - 1):
            assert prices[i] <= prices[i + 1], (
                f"Prices not ascending at index {i}: {prices[i]} > {prices[i + 1]}"
            )


@pytest.mark.integration
async def test_search_sold_listings_all_sold(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("search_sold_listings", {"query": "Roland"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    listings = data["data"]["listings"]
    assert len(listings) > 0
    for listing in listings:
        assert listing["state"]["slug"] == "sold", (
            f"Non-sold listing returned: {listing['title']} (state={listing['state']['slug']})"
        )


@pytest.mark.integration
async def test_get_price_guide_ordering(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_price_guide", {"query": "Roland Juno"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    estimated = data["data"]["estimated_value"]
    low = float(estimated["price_low"]["amount"])
    med = float(estimated["price_med"]["amount"])
    high = float(estimated["price_high"]["amount"])
    assert low > 0, "price_low must be positive"
    assert low <= med, f"price_low {low} > price_med {med}"
    assert med <= high, f"price_med {med} > price_high {high}"


@pytest.mark.integration
async def test_find_deals_discount_threshold(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool(
        "find_deals", {"query": "guitar", "min_discount_pct": 15}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    for deal in data["data"]["deals"]:
        assert deal["discount_pct"] >= 15, (
            f"Deal below discount threshold: {deal['title']} discount={deal['discount_pct']}%"
        )
        assert deal["est_profit_usd"] > 0, (
            f"Deal has non-positive profit: {deal['title']} profit={deal['est_profit_usd']}"
        )


@pytest.mark.integration
async def test_find_deals_max_price_filter(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool(
        "find_deals", {"query": "guitar", "max_price": "500"}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    for deal in data["data"]["deals"]:
        assert deal["list_price"] <= 500, (
            f"Deal price {deal['list_price']} exceeds max_price=500: {deal['title']}"
        )


@pytest.mark.integration
async def test_find_deals_sorted_by_profit(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("find_deals", {"query": "synthesizer"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    deals = data["data"]["deals"]
    if len(deals) > 1:
        profits = [d["est_profit_usd"] for d in deals]
        for i in range(len(profits) - 1):
            assert profits[i] >= profits[i + 1], (
                f"Deals not sorted by profit at index {i}: {profits[i]} < {profits[i + 1]}"
            )
```

- [ ] **Step 2: Run against sandbox**

```bash
uv run pytest tests/integration/test_pricing.py -m integration -v
```

Expected: 8 tests pass. `test_find_deals_*` may produce 0 deals if no arbitrage opportunities exist - that's acceptable, the assertions are vacuously true over empty lists.

- [ ] **Step 3: Commit**

```bash
git add tests/integration/test_pricing.py
git commit -m "test: add pricing and find_deals integration tests"
```

---

## Task 5: test_listings.py

**Files:**

- Create: `tests/integration/test_listings.py`

Response shape: `find_my_listings` returns `data = {"listings": [...], "total": N}`. Each listing: `{"id": N, "state": {"slug": "live|draft|ended"}, ...}`. `get_listing` returns the raw listing object.

- [ ] **Step 1: Create test_listings.py**

```python
from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_find_my_listings_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("find_my_listings", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert isinstance(data["data"]["listings"], list)


@pytest.mark.integration
async def test_find_my_listings_live_filter(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("find_my_listings", {"state": "live"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    for listing in data["data"]["listings"]:
        assert listing["state"]["slug"] == "live", (
            f"Non-live listing returned with state=live filter: {listing}"
        )


@pytest.mark.integration
async def test_find_my_listings_draft_filter(mcp_client: object, known_listing_id: str) -> None:
    # known_listing_id is a draft - ensures at least one draft exists
    content, _ = await mcp_client.call_tool("find_my_listings", {"state": "draft"})
    data = json.loads(content[0].text)
    assert data["success"] is True
    draft_ids = [str(l["id"]) for l in data["data"]["listings"]]
    assert known_listing_id in draft_ids, (
        f"known_listing_id {known_listing_id} not found in draft listings: {draft_ids}"
    )
    for listing in data["data"]["listings"]:
        assert listing["state"]["slug"] == "draft", (
            f"Non-draft listing returned with state=draft filter: {listing}"
        )


@pytest.mark.integration
async def test_get_listing_id_matches(mcp_client: object, known_listing_id: str) -> None:
    content, _ = await mcp_client.call_tool("get_listing", {"listing_id": known_listing_id})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert str(data["data"]["id"]) == known_listing_id, (
        f"Returned listing id {data['data']['id']} != requested {known_listing_id}"
    )
```

- [ ] **Step 2: Run against sandbox**

```bash
uv run pytest tests/integration/test_listings.py -m integration -v
```

Expected: 4 tests pass. `test_find_my_listings_draft_filter` requires `known_listing_id` fixture to have successfully created the draft.

- [ ] **Step 3: Commit**

```bash
git add tests/integration/test_listings.py
git commit -m "test: add listing retrieval integration tests"
```

---

## Task 6: test_orders.py

**Files:**

- Create: `tests/integration/test_orders.py`

Response shape: `get_orders` returns `data = {"orders": [...], "total": N, ...}`. Each order has `updated_at` (ISO 8601 string), `id`, `status`. `get_order` returns the raw order object.

- [ ] **Step 1: Create test_orders.py**

```python
from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_get_orders_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_orders", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert isinstance(data["data"]["orders"], list)


@pytest.mark.integration
async def test_get_orders_updated_start_date_filter(mcp_client: object) -> None:
    start_date = "2020-01-01"
    content, _ = await mcp_client.call_tool(
        "get_orders", {"updated_start_date": start_date}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    for order in data["data"]["orders"]:
        assert order["updated_at"] >= start_date, (
            f"Order updated_at {order['updated_at']} is before filter date {start_date}"
        )


@pytest.mark.integration
async def test_get_orders_awaiting_shipment_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_orders_awaiting_shipment", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert isinstance(data["data"]["orders"], list)


@pytest.mark.integration
async def test_get_order_id_matches(mcp_client: object, order_id: str) -> None:
    content, _ = await mcp_client.call_tool("get_order", {"order_id": order_id})
    data = json.loads(content[0].text)
    assert data["success"] is True
    # get_order returns raw API response; id may be int or string
    assert str(data["data"].get("id") or data["data"].get("order_number")) == order_id, (
        f"Returned order does not match requested id {order_id}"
    )
```

- [ ] **Step 2: Run against sandbox**

```bash
uv run pytest tests/integration/test_orders.py -m integration -v
```

Expected: 3 tests pass, 1 skipped (`test_get_order_id_matches` skips without `TEST_ORDER_ID`).

- [ ] **Step 3: Commit**

```bash
git add tests/integration/test_orders.py
git commit -m "test: add order retrieval integration tests"
```

---

## Task 7: test_negotiations.py

**Files:**

- Create: `tests/integration/test_negotiations.py`

Response shape: `get_negotiations` returns whatever the Reverb API returns for `/my/negotiations`. The sandbox may have zero negotiations - empty list is valid.

- [ ] **Step 1: Create test_negotiations.py**

```python
from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_get_negotiations_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_negotiations", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    # negotiations key may vary; assert response is a dict with at least one list field
    assert any(isinstance(v, list) for v in data["data"].values()), (
        f"Expected at least one list field in negotiations response: {data['data']}"
    )
```

- [ ] **Step 2: Run against sandbox**

```bash
uv run pytest tests/integration/test_negotiations.py -m integration -v
```

Expected: 1 test passes.

- [ ] **Step 3: Commit**

```bash
git add tests/integration/test_negotiations.py
git commit -m "test: add negotiations integration test"
```

---

## Task 8: test_shop.py

**Files:**

- Create: `tests/integration/test_shop.py`

`get_shop` returns raw `/shop` response (fields include `name`, `slug` from the Reverb shop object). `get_vacation_status` returns raw `/shop/vacation` response. `get_messages` returns `data = {"conversations": [...], "_links": {...}}`. `get_feedback_received`/`get_feedback_sent` return raw responses.

- [ ] **Step 1: Create test_shop.py**

```python
from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_get_shop_has_name_and_slug(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_shop", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    shop = data["data"]
    assert shop.get("name"), f"Shop missing name: {shop}"
    assert shop.get("slug"), f"Shop missing slug: {shop}"


@pytest.mark.integration
async def test_get_vacation_status_has_boolean_field(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_vacation_status", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    vacation = data["data"]
    # Reverb returns vacation status as a dict; assert at least one boolean field is present
    bool_fields = [k for k, v in vacation.items() if isinstance(v, bool)]
    assert bool_fields, f"No boolean field in vacation response: {vacation}"


@pytest.mark.integration
async def test_get_messages_returns_conversations(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_messages", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert isinstance(data["data"]["conversations"], list)


@pytest.mark.integration
async def test_get_messages_unread_only(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_messages", {"unread_only": True})
    data = json.loads(content[0].text)
    assert data["success"] is True
    conversations = data["data"]["conversations"]
    for conv in conversations:
        # Reverb conversations use is_read; all returned conversations must be unread
        assert conv.get("is_read") is False, (
            f"Read conversation returned with unread_only=True: {conv}"
        )


@pytest.mark.integration
async def test_get_feedback_received_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_feedback_received", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert any(isinstance(v, list) for v in data["data"].values()), (
        f"Expected at least one list field in feedback response: {data['data']}"
    )


@pytest.mark.integration
async def test_get_feedback_sent_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_feedback_sent", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert any(isinstance(v, list) for v in data["data"].values()), (
        f"Expected at least one list field in feedback response: {data['data']}"
    )
```

- [ ] **Step 2: Run against sandbox**

```bash
uv run pytest tests/integration/test_shop.py -m integration -v
```

Expected: 6 tests pass. If `test_get_vacation_status_has_boolean_field` fails, print the raw response and update the assertion to match the actual field name.

- [ ] **Step 3: Commit**

```bash
git add tests/integration/test_shop.py
git commit -m "test: add shop, messages, and feedback integration tests"
```

---

## Task 9: test_payments.py

**Files:**

- Create: `tests/integration/test_payments.py`

`get_payouts` returns `data = {"payouts": [...], "_links": {...}}`. Each payout has a `created_at` ISO 8601 string. `get_payout_line_items` and `get_order_payments` return raw API responses.

- [ ] **Step 1: Create test_payments.py**

```python
from __future__ import annotations

import json

import pytest


@pytest.mark.integration
async def test_get_payouts_returns_list(mcp_client: object) -> None:
    content, _ = await mcp_client.call_tool("get_payouts", {})
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert isinstance(data["data"]["payouts"], list)


@pytest.mark.integration
async def test_get_payouts_date_range_filter(mcp_client: object) -> None:
    start = "2020-01-01"
    end = "2030-01-01"
    content, _ = await mcp_client.call_tool(
        "get_payouts",
        {"created_start_date": start, "created_end_date": end},
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    for payout in data["data"]["payouts"]:
        created = payout.get("created_at", "")
        assert created >= start, f"Payout created_at {created} before start {start}"
        assert created <= end, f"Payout created_at {created} after end {end}"


@pytest.mark.integration
async def test_get_payout_line_items_returns_list(
    mcp_client: object, payout_id: str
) -> None:
    content, _ = await mcp_client.call_tool(
        "get_payout_line_items", {"payout_id": payout_id}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert any(isinstance(v, list) for v in data["data"].values()), (
        f"Expected at least one list in line_items response: {data['data']}"
    )


@pytest.mark.integration
async def test_get_order_payments_returns_list(
    mcp_client: object, order_id: str
) -> None:
    content, _ = await mcp_client.call_tool(
        "get_order_payments", {"order_id": order_id}
    )
    data = json.loads(content[0].text)
    assert data["success"] is True
    assert any(isinstance(v, list) for v in data["data"].values()), (
        f"Expected at least one list in order_payments response: {data['data']}"
    )
```

- [ ] **Step 2: Run against sandbox**

```bash
uv run pytest tests/integration/test_payments.py -m integration -v
```

Expected: 2 tests pass, 2 skipped (payout_id/order_id fixtures skip without env vars).

- [ ] **Step 3: Commit**

```bash
git add tests/integration/test_payments.py
git commit -m "test: add payment and payout integration tests"
```

---

## Task 10: Update .env.example and run full suite

**Files:**

- Modify: `.env.example`

- [ ] **Step 1: Update .env.example**

Add to `.env.example`:

```env
# Optional: set to enable order/payout integration tests
# Requires sandbox orders created via a separate buyer account (see AGENTS.md)
TEST_ORDER_ID=
TEST_PAYOUT_ID=
```

- [ ] **Step 2: Run full integration suite**

```bash
uv run pytest tests/integration/ -m integration -v
```

Expected: Reference (4), pricing (8), listings (4), orders (3 pass + 1 skip), negotiations (1), shop (6), payments (2 pass + 2 skip) = 28 pass, 3 skip, 0 fail.

- [ ] **Step 3: Confirm unit tests unaffected**

```bash
uv run pytest -m "not integration" -q
```

Expected: All existing unit tests pass, coverage >= 80%.

- [ ] **Step 4: Commit**

```bash
git add .env.example
git commit -m "docs: document TEST_ORDER_ID and TEST_PAYOUT_ID env vars"
```
