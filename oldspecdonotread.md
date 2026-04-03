# Reverb MCP Server & Skill — Implementation Specification

## 1. Project Overview

Build two deliverables:

1. **`reverb-mcp-server`** — An MCP (Model Context Protocol) server that wraps the Reverb.com REST API, exposing tools for listing management, order fulfillment, pricing research, shop administration, and messaging.
2. **`reverb-reseller` skill** — A SKILL.md (with bundled references) that teaches Claude how to use the MCP server effectively and apply expert reselling strategy to maximize value on Reverb.

---

## 2. MCP Server Specification

### 2.1 Tech Stack

- Language: Python 3.11+
- Protocol: `mcp` (official Python MCP SDK — `pip install mcp`)
- Transport: stdio (for Claude Code / local) and SSE (for Claude.ai connector)
- HTTP client: `requests`
- Config: `python-dotenv` for `.env` loading
- Linting: `ruff`
- Type checking: `mypy` with `types-requests`
- Testing: `pytest`, `pytest-cov`, `pytest-mock`


### 2.2 Authentication

Reverb uses **Personal Access Tokens** (non-expiring). The server loads config via `python-dotenv`:

```python
# config.py
from dotenv import load_dotenv
import os

load_dotenv()

REVERB_API_TOKEN: str = os.environ["REVERB_API_TOKEN"]
REVERB_ENV: str = os.getenv("REVERB_ENV", "production")
BASE_URL: str = (
    "https://sandbox.reverb.com/api"
    if REVERB_ENV == "sandbox"
    else "https://api.reverb.com/api"
)
```

```
# .env
REVERB_API_TOKEN=<bearer_token>
REVERB_ENV=production|sandbox
```

All requests via `requests.Session` must include default headers:

```python
session = requests.Session()
session.headers.update({
    "Authorization": f"Bearer {REVERB_API_TOKEN}",
    "Content-Type": "application/hal+json",
    "Accept": "application/hal+json",
    "Accept-Version": "3.0",
})
```

### 2.3 Rate Limiting

- Reverb returns HTTP `429` when rate-limited.
- The server must implement exponential backoff with jitter (initial 1s, max 60s, 5 retries).
- Expose a `rate_limit_remaining` field in tool responses when headers are available.
- Batch operations (bulk price updates, mass relists) must use an internal queue with configurable concurrency (default: 2 req/s).

Implementation sketch for `utils/rate_limiter.py`:

```python
import random
import time
from requests import Response

MAX_RETRIES: int = 5
INITIAL_BACKOFF: float = 1.0
MAX_BACKOFF: float = 60.0

def retry_with_backoff(
    request_fn: Callable[[], Response],
    max_retries: int = MAX_RETRIES,
) -> Response:
    for attempt in range(max_retries):
        response = request_fn()
        if response.status_code != 429:
            return response
        backoff = min(INITIAL_BACKOFF * (2 ** attempt), MAX_BACKOFF)
        jitter = random.uniform(0, backoff * 0.5)
        time.sleep(backoff + jitter)
    return response  # final attempt result
```

### 2.4 Error Handling

All tools return a standardized `ToolResult`:

```python
from typing import Any, TypedDict

class ErrorInfo(TypedDict, total=False):
    code: str
    message: str
    details: str

class ToolResult(TypedDict):
    success: bool
    data: dict[str, Any]
    error: ErrorInfo | None
```

Map Reverb HTTP error responses in `utils/errors.py`:

```python
def normalize_error(response: requests.Response) -> ToolResult:
    match response.status_code:
        case 401:
            # Token invalid — surface re-auth instructions
        case 404:
            # Resource not found
        case 422:
            # Validation errors — return field-level messages from response body
        case 429:
            # Rate limited — should have been retried by rate_limiter; surface if exhausted
        case status if status >= 500:
            # Reverb server error — retry once, then surface
```

### 2.5 Pagination

Reverb uses HAL `_links.next.href` / `_links.prev.href` for pagination. Tools that return collections must:
- Accept optional `page` and `per_page` params
- Follow `_links.next` automatically when the caller requests `all: true`
- Default to first page only to stay within rate limits

---

### 2.6 MCP Tools

Each tool maps to one or more Reverb API endpoints. Group into resource domains.

#### 2.6.1 Listings

| Tool Name | Method | Endpoint(s) | Description |
|---|---|---|---|
| `create_listing` | POST | `/listings` | Create a draft listing. Accepts make, model, condition_uuid, category_uuids, price, description, photos (URLs), shipping_profile_id, sku, year, finish, offers_enabled, has_inventory, inventory, videos, upc. Returns listing object with ID. |
| `update_listing` | PUT | `/listings/{id}` | Update any field on an existing listing. Same params as create, all optional. |
| `publish_listing` | PUT | `/listings/{id}` | Publish a draft. Sends `{ "publish": "true" }`. |
| `end_listing` | PUT | `/my/listings/{id}/state/end` | End a live listing. Requires `reason`: `not_sold` or `reverb_sale`. |
| `get_listing` | GET | `/listings/{id}` | Fetch full listing details by ID. |
| `find_my_listings` | GET | `/my/listings` | Search own listings. Params: `sku`, `state` (all/live/draft/ended), `query`, `page`, `per_page`. |
| `delete_draft` | DELETE | `/my/listings/{id}` | Delete a draft listing (drafts only). |
| `update_listing_images` | PUT | `/listings/{id}` | Replace or append photos array. Accepts ordered list of image URLs. |
| `bump_listing` | POST | `/my/listings/{id}/bump` | Bump a listing for visibility. |
| `create_sale` | POST | `/my/listings/{id}/sales` | Put listing on sale. Params: percentage or sale_price. |
| `send_direct_offer` | POST | endpoint from `_links` | Send a direct offer to watchers. Params: price, shipping. |

#### 2.6.2 Orders

| Tool Name | Method | Endpoint(s) | Description |
|---|---|---|---|
| `get_orders` | GET | `/my/orders/selling/all` | Fetch all selling orders. Filter by `updated_start_date`, `updated_end_date`. |
| `get_orders_awaiting_shipment` | GET | `/my/orders/selling/awaiting_shipment` | Orders needing shipment. |
| `get_order` | GET | `/my/orders/selling/{id}` | Single order details including buyer address, fees, payout amounts. |
| `ship_order` | POST | `/my/orders/selling/{id}/ship` | Mark shipped. Params: `provider`, `tracking_number`. |
| `mark_picked_up` | POST | `/my/orders/selling/{id}/mark_picked_up` | For local pickup orders. |

#### 2.6.3 Negotiations & Offers

| Tool Name | Method | Endpoint(s) | Description |
|---|---|---|---|
| `get_negotiations` | GET | `/my/negotiations` | List active negotiations (offers received). |
| `respond_to_offer` | POST/PUT | per negotiation `_links` | Accept, reject, or counter an offer. Params: `action` (accept/reject/counter), `counter_price`. |

#### 2.6.4 Pricing & Market Research

| Tool Name | Method | Endpoint(s) | Description |
|---|---|---|---|
| `search_listings` | GET | `/listings` | Public search. Params: `query`, `category_uuid`, `condition`, `price_min`, `price_max`, `make`, `model`, `year`, `sort` (price_asc, price_desc, date), `state` (live/sold). |
| `search_sold_listings` | GET | `/listings` | Same as search but filtered to `state=sold` for price comps. |
| `get_price_guide` | GET | `/comparison_shopping` | Comparison shopping / price guide data. Params: `query`. Returns price ranges and recent transactions. |
| `get_categories` | GET | `/categories/flat` | Full category tree with UUIDs. |
| `get_listing_conditions` | GET | `/listing_conditions` | Condition names and UUIDs. |

#### 2.6.5 Shop Management

| Tool Name | Method | Endpoint(s) | Description |
|---|---|---|---|
| `get_shop` | GET | `/shop` | Shop details including shipping profiles. |
| `set_vacation_mode` | PUT | `/shop/vacation` | Toggle vacation mode on/off. |
| `get_messages` | GET | `/my/conversations` | List conversations. |
| `send_message` | POST | `/my/conversations` | Reply to or start a conversation. Params: `listing_id`, `recipient_id`, `body`. |
| `get_feedback` | GET | `/my/feedback` | View received feedback. |
| `leave_feedback` | POST | per order `_links.feedback_for_buyer` | Leave buyer feedback. |

#### 2.6.6 Payments

| Tool Name | Method | Endpoint(s) | Description |
|---|---|---|---|
| `get_payouts` | GET | `/my/payouts` | List payout history. |
| `get_order_payments` | GET | `/my/payments/selling?order_id={id}` | Payment details for a specific order. |

#### 2.6.7 Reference Data

| Tool Name | Method | Endpoint(s) | Description |
|---|---|---|---|
| `get_shipping_regions` | GET | `/shipping/regions` | All available shipping region codes. |
| `get_currencies` | GET | `/currencies/listing` | Supported listing currencies. |

---

### 2.7 MCP Resources (Read-Only Context)

Expose these as MCP **resources** (not tools) so the model can pull them into context:

| Resource URI | Description |
|---|---|
| `reverb://shop/profile` | Current shop name, ID, shipping profiles, settings |
| `reverb://reference/conditions` | Cached condition UUID table |
| `reverb://reference/categories` | Cached category tree (refresh daily) |
| `reverb://reference/shipping-regions` | Shipping region codes |

Cache reference data locally with a TTL of 24 hours.

### 2.8 MCP Prompts

Pre-built prompt templates exposed via `prompts/list`:

| Prompt Name | Description |
|---|---|
| `price_my_item` | Guides user through providing make/model/condition, then runs sold listing search and price guide to recommend a price. |
| `create_optimized_listing` | Walks through building a high-converting listing with best practices baked in. |
| `daily_seller_dashboard` | Fetches awaiting shipment, recent orders, active offers, and summarizes action items. |
| `competitive_analysis` | Searches active and sold listings for a given item and produces a pricing/positioning report. |

---

### 2.9 Project Structure

```
reverb-mcp-server/
  pyproject.toml            # Project metadata, dependencies, tool config
  .env.example
  README.md
  src/
    reverb_mcp/
      __init__.py
      server.py             # MCP server entry — stdio + SSE transport
      client.py             # ReverbClient class (auth, headers, retry, pagination)
      config.py             # Settings via python-dotenv, pydantic or dataclass
      tools/
        __init__.py
        listings.py         # All listing tools
        orders.py           # Order tools
        negotiations.py     # Offer/negotiation tools
        pricing.py          # Search, price guide, comparison
        shop.py             # Shop, messages, feedback, vacation
        payments.py         # Payouts, order payments
        reference.py        # Categories, conditions, regions, currencies
      resources/
        __init__.py
        shop.py             # Shop profile resource
        reference.py        # Cached reference data resources
      prompts/
        __init__.py
        templates.py        # Prompt templates
      utils/
        __init__.py
        rate_limiter.py     # Token bucket + exponential backoff with jitter
        pagination.py       # HAL _links follower
        errors.py           # Error normalization → standardized dict
        cache.py            # TTL cache for reference data (dict-based, no Redis)
  tests/
    __init__.py
    conftest.py             # Shared fixtures: mock ReverbClient, sample responses
    unit/
      __init__.py
      test_client.py        # Auth headers, base URL selection, request building
      test_rate_limiter.py  # Backoff timing, jitter, retry exhaustion
      test_pagination.py    # HAL _links following, page accumulation
      test_errors.py        # Status code mapping, error shape normalization
      test_cache.py         # TTL expiry, cache miss/hit
    integration/
      __init__.py
      test_listings.py      # CRUD against sandbox
      test_orders.py        # Order retrieval against sandbox
      test_pricing.py       # Search + price guide against sandbox
      test_reference.py     # Categories, conditions against sandbox
    tools/
      __init__.py
      test_listings_tools.py    # Tool input validation, response shaping (mocked)
      test_orders_tools.py
      test_negotiations_tools.py
      test_pricing_tools.py
      test_shop_tools.py
      test_payments_tools.py
      test_reference_tools.py
```

### 2.10 Python Configuration Files

#### `pyproject.toml`

```toml
[project]
name = "reverb-mcp-server"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "mcp",
    "requests",
    "python-dotenv",
]

[project.optional-dependencies]
dev = [
    "mypy",
    "pytest",
    "pytest-cov",
    "pytest-mock",
    "ruff",
    "types-requests",
]

[project.scripts]
reverb-mcp = "reverb_mcp.server:main"

[tool.ruff]
target-version = "py311"
line-length = 100

[tool.ruff.lint]
select = [
    "E",    # pycodestyle errors
    "W",    # pycodestyle warnings
    "F",    # pyflakes
    "I",    # isort
    "N",    # pep8-naming
    "UP",   # pyupgrade
    "B",    # flake8-bugbear
    "SIM",  # flake8-simplify
    "TCH",  # flake8-type-checking
    "RUF",  # ruff-specific
]

[tool.mypy]
python_version = "3.11"
strict = true
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true

[tool.pytest.ini_options]
testpaths = ["tests"]
markers = [
    "integration: marks tests that hit the Reverb sandbox (deselect with '-m not integration')",
]
addopts = "--cov=src/reverb_mcp --cov-report=term-missing --cov-fail-under=80"
```

### 2.11 Type Annotations & Mypy

All code must pass `mypy --strict`. Key conventions:

- Every function has full param and return type annotations
- Use `TypedDict` for Reverb API response shapes (listing, order, price guide, etc.)
- Use `dataclass` or `NamedTuple` for internal domain objects (e.g., `PriceRecommendation`, `ToolResult`)
- `ReverbClient` methods return `dict[str, Any]` for raw API responses; tool wrappers narrow the type
- Use `TYPE_CHECKING` guard for imports only needed by mypy

Example typed response:

```python
from typing import TypedDict

class ToolResult(TypedDict):
    success: bool
    data: dict[str, Any]
    error: dict[str, str] | None

class ListingCondition(TypedDict):
    name: str
    uuid: str
```

### 2.12 Testing Strategy

#### Unit Tests (pytest + pytest-mock)
- Mock all HTTP calls via `pytest-mock`'s `mocker.patch` on `requests.Session.request`
- Store mock response JSON in `tests/fixtures/` as `.json` files
- Test every tool function with: valid input, missing required params, API error responses
- Test rate limiter: mock `time.sleep`, assert backoff intervals and jitter range
- Test pagination: mock multi-page HAL responses, assert all pages accumulated
- Test cache: mock `time.time`, assert TTL expiry and refresh

```python
# Example: tests/tools/test_listings_tools.py
def test_create_listing_success(mocker: MockerFixture) -> None:
    mock_response = mocker.patch("reverb_mcp.client.ReverbClient.post")
    mock_response.return_value = {"listing": {"id": 123, "state": "draft"}}

    result = create_listing(make="Fender", model="Stratocaster", ...)
    assert result["success"] is True
    assert result["data"]["listing"]["id"] == 123


def test_create_listing_missing_make(mocker: MockerFixture) -> None:
    result = create_listing(make="", model="Stratocaster", ...)
    assert result["success"] is False
    assert "make" in result["error"]["message"]
```

#### Integration Tests (sandbox)
- Gated behind `@pytest.mark.integration`
- Require `REVERB_API_TOKEN` and `REVERB_ENV=sandbox` in env
- Run with: `pytest -m integration`
- Each test creates its own draft listing, operates on it, then cleans up (delete draft)
- Order tests are read-only (cannot create orders via API)

#### Coverage
- Enforce 80% minimum via `--cov-fail-under=80` in pytest config
- Target 90%+ on `client.py`, `utils/`, and all tool modules
- Integration tests excluded from coverage gate (may not run in CI)

#### Linting & Type Checking in CI

```bash
# Makefile targets
lint:
	ruff check src/ tests/
	ruff format --check src/ tests/

typecheck:
	mypy src/

test:
	pytest

test-integration:
	pytest -m integration

all: lint typecheck test
```

---

## 3. Skill Specification

### 3.1 Metadata

```yaml
---
name: reverb-reseller
description: >
  Expert guidance for selling musical production equipment on Reverb.com
  using the reverb-mcp-server. Use this skill whenever the user wants to
  list gear on Reverb, price items for resale, manage orders, optimize
  listings, research market value of musical equipment, run a Reverb
  shop, handle offers/negotiations, or asks anything about selling on
  Reverb. Also trigger when the user mentions "Reverb", "reverb.com",
  "sell my gear", "list my pedal/synth/guitar", "price check", or
  "what's my gear worth".
---
```

### 3.2 SKILL.md Structure

```
reverb-reseller/
  SKILL.md
  references/
    pricing_strategy.md
    listing_optimization.md
    api_tool_reference.md
    condition_guide.md
```

### 3.3 SKILL.md Content Outline

#### Section 1: Overview
- What the MCP server provides (tool groups: listings, orders, pricing, shop, payments)
- Authentication prerequisite: user must have `REVERB_API_TOKEN` set
- Sandbox vs production: always confirm which environment before writes

#### Section 2: Workflow — Pricing an Item
Step-by-step instructions for the model:

1. Ask user for make, model, condition, and any notable features (year, finish, mods, accessories)
2. Call `search_sold_listings` with make + model to get recent sold prices
3. Call `get_price_guide` for the same query to get estimated value range
4. Call `search_listings` (state=live) to see current competition
5. Analyze results:
   - Compute median and range of last 10 sold prices
   - Note condition distribution (most sales at "excellent" vs "good")
   - Count active competing listings and their price range
6. Recommend a list price:
   - Target: median sold price + 5-10% (to allow for offers)
   - Account for Reverb fees (~7.7% total: 5% selling + 2.7% payment processing)
   - If including shipping in price, add estimated shipping cost
   - If item is discontinued/rare, bias toward upper quartile
   - If item has a new model successor, bias toward lower quartile
7. Present recommendation with reasoning; read `references/pricing_strategy.md` for edge cases

#### Section 3: Workflow — Creating an Optimized Listing
1. Gather info: make, model, condition, description, photos, price, shipping preference
2. Call `get_categories` to find correct category UUID(s)
3. Call `get_listing_conditions` to map user's condition description to UUID
4. Read `references/listing_optimization.md` for title and description best practices
5. Call `create_listing` with all fields populated
6. Call `update_listing_images` if photos need specific ordering
7. Confirm draft with user before calling `publish_listing`

Key listing optimization rules (summarized; full detail in reference):
- Title: Brand + Model + Key Specs + Color/Finish + Year — max ~80 chars
- Description: lead with what it is, then condition details, then what's included
- Photos: minimum 5, first photo = hero shot (front, clean background), include serial number shot
- Enable offers (`offers_enabled: true`) unless MAP-restricted
- Use shipping profiles over inline rates
- Set SKU for every listing (enables sync and lookup)

#### Section 4: Workflow — Daily Seller Operations
Model should proactively suggest this when user asks about their shop status:

1. Call `get_orders_awaiting_shipment` — list items to ship today
2. Call `get_negotiations` — list pending offers to respond to
3. Call `get_messages` — check for unread buyer messages
4. For each awaiting order: remind user of 1-business-day ship target
5. For each offer: use pricing workflow to evaluate; recommend accept/counter/reject
6. For messages: flag any that have been waiting >4 hours

#### Section 5: Workflow — Handling Offers & Negotiations
1. When an offer comes in, look up the listing's current price
2. Run a quick price comp (`search_sold_listings`) to validate the offer against market
3. Decision framework:
   - Offer >= 85% of ask and >= median sold → recommend accept
   - Offer 70-85% of ask → recommend counter at ~90% of ask
   - Offer < 70% of ask → recommend reject or counter at full ask
   - Factor in days-on-market: if listed >30 days, lower thresholds by 5%
4. Call `respond_to_offer` with the chosen action

#### Section 6: Workflow — Post-Sale
1. After `ship_order`, remind user to:
   - Save tracking number for records
   - Message buyer with shipping confirmation and ETA
2. After delivery (status = received), prompt user to `leave_feedback`
3. Log sale data for tax tracking: sale price, fees (selling_fee + direct_checkout_fee + shipping_label_fee), net payout

#### Section 7: Tool Reference
Point to `references/api_tool_reference.md` for full parameter docs. Summarize the most-used tools inline:
- `search_sold_listings` — the single most important tool for pricing
- `create_listing` — required fields: make, model, condition.uuid, price, category_uuids
- `get_orders_awaiting_shipment` — daily driver for fulfillment
- `respond_to_offer` — always validate against market before responding

#### Section 8: Common Pitfalls
- Forgetting `state=all` when searching own listings (misses drafts)
- Setting `inventory=0` ends the listing immediately
- Shipping profiles can't be created via API — must be set up manually on Reverb
- `reverb_sale` end reason triggers a selling fee on the monthly bill
- Photos are ordered by array position — first URL = hero image

### 3.4 Reference Files

#### `references/pricing_strategy.md`
Deep dive on:
- How to interpret price guide data (median vs mean, outlier filtering)
- Condition-adjusted pricing multipliers (Mint ~1.15x median, Good ~0.85x)
- Seasonal timing (Nov-Dec peak, post-NAMM January dips for new gear)
- Discontinued/vintage premiums vs new-model-release depreciation
- Fee math: net payout = sale_price - (sale_price * 0.05) - (total * 0.027) - shipping_label_fee
- "Free shipping" strategy: bake estimated shipping into list price, improves conversion
- When to use Reverb bumps vs price drops vs sales

#### `references/listing_optimization.md`
Deep dive on:
- Title formula: `[Brand] [Model] [Variant/Version] [Color/Finish] [Year]`
- Description structure: What / Condition / Included / Shipping
- Photo requirements: minimum 5, hero shot first, serial number, close-ups of blemishes
- Category-specific tips:
  - Synths: include firmware version, any loaded presets
  - Audio interfaces: driver compatibility (macOS/Windows/Linux)
  - Monitors/speakers: note weight for shipping cost impact, suggest local pickup
  - Software/plugins: verify license transferability before listing
  - Vintage gear: provenance, service records, recap history
- SEO: include common search terms in description (not keyword stuffing)
- Offers: enable by default, sets psychological "negotiable" signal

#### `references/api_tool_reference.md`
- Full parameter table for every MCP tool
- Required vs optional fields
- Example payloads and responses
- Condition UUID lookup table
- Common `_links` actions and when to use them

#### `references/condition_guide.md`
- Reverb condition scale with UUIDs:
  - Non Functioning → Poor → Fair → Good → Very Good → Excellent → Mint → Brand New
- How to map real-world condition to Reverb scale
- When to use B-Stock or Mint (with inventory) — account eligibility required
- Photography guidance per condition tier

---

## 4. Implementation Order

For Claude Code, implement in this order:

1. **Project scaffold** — `pyproject.toml`, directory structure, `.env.example`, `config.py` (dotenv loading), empty `__init__.py` files
2. **ReverbClient** — `client.py` with `requests.Session`, auth headers, base URL selection, `get`/`post`/`put`/`delete` methods. Wire up `rate_limiter.py` (exponential backoff), `pagination.py` (HAL follower), `errors.py` (status code mapping). Write unit tests for all four modules.
3. **Reference data tools** — categories, conditions, regions, currencies + `cache.py`. Unit tests with mocked responses.
4. **Pricing tools** — search_listings, search_sold_listings, get_price_guide. Unit tests + sandbox integration tests.
5. **Listing tools** — create, update, publish, end, images, bump, sales, direct offers. Unit tests + sandbox integration test (create draft → update → end → delete).
6. **Order tools** — get orders, ship, mark picked up. Unit tests + read-only sandbox integration tests.
7. **Negotiation tools** — get, respond. Unit tests.
8. **Shop tools** — messages, feedback, vacation, shop profile. Unit tests.
9. **Payment tools** — payouts, order payments. Unit tests.
10. **MCP resources** — cached reference data exposed as MCP resources.
11. **MCP prompts** — price_my_item, create_optimized_listing, daily_seller_dashboard, competitive_analysis.
12. **MCP server entry** — `server.py` wiring all tools/resources/prompts, stdio + SSE transport via CLI flag.
13. **Skill files** — SKILL.md + all reference docs.
14. **CI gates** — `ruff check`, `ruff format --check`, `mypy --strict`, `pytest` with coverage gate.

---

## 5. Environment & Config

```env
# .env.example
REVERB_API_TOKEN=your_personal_access_token
REVERB_ENV=production          # or "sandbox"
RATE_LIMIT_RPS=2               # requests per second
CACHE_TTL_HOURS=24             # reference data cache
LOG_LEVEL=info                 # debug|info|warn|error
```

---

## 6. Key Design Decisions to Confirm Before Implementation

1. **Stdio vs SSE vs both** — If targeting Claude Code only, stdio suffices. For Claude.ai connector usage, SSE is needed. Recommend supporting both via a CLI flag (`--transport stdio|sse`). The `mcp` Python SDK supports both.
2. **Bulk operations** — Should `create_listing` accept an array for batch creation? Recommend single-item only with a separate `batch_create_listings` tool that queues internally via `rate_limiter`.
3. **Image hosting** — Reverb accepts image URLs. The MCP server does not host images. User must provide publicly accessible URLs or use a separate image upload service.
4. **Price guide availability** — The `/comparison_shopping` endpoint may have limited data for niche items. The skill should fall back to `search_sold_listings` analysis when price guide data is sparse.
5. **Webhook support** — Reverb doesn't document webhooks. Polling is the only option for order status changes. Consider an optional polling daemon that surfaces notifications, but keep it out of v1 scope.
6. **Sync vs async** — Use synchronous `requests`. The `mcp` SDK's Python server handles concurrency at the transport layer. Reverb's rate limits are the throughput bottleneck, not client-side I/O, so async adds complexity with no benefit. If a future batch/polling feature needs concurrency, use `concurrent.futures.ThreadPoolExecutor` with the existing `requests` client.
7. **Python version floor** — 3.11+ for `TypedDict` improvements, `tomllib`, and `StrEnum`. All type annotations use modern syntax (`dict[str, Any]` not `Dict[str, Any]`).
