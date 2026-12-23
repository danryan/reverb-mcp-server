# AGENTS.md

## Project

`reverb-mcp-server` — an MCP server wrapping the Reverb.com REST API for musical equipment resale, plus a `reverb-reseller` skill teaching Claude to use it effectively.

## Stack

- **Python 3.11+** with modern syntax: `dict[str, Any]` not `Dict`, `X | None` not `Optional[X]`
- **Dependency management:** uv (`pyproject.toml` + `uv.lock`)
- **MCP SDK:** `mcp[cli]` — use `FastMCP` class from `mcp.server.fastmcp`
- **HTTP:** `requests`
- **Config:** `python-dotenv`
- **Lint/format:** `ruff`
- **Types:** `mypy --strict`, `types-requests`
- **Test:** `pytest`, `pytest-cov`, `pytest-mock`

No other runtime dependencies. Do not add `httpx`, `aiohttp`, `pydantic`, or anything else.

## Project Structure

Initialize with `uv init --lib reverb-mcp-server` to get the `src/` layout. Then add the test tree manually.

```text
reverb-mcp-server/
├── pyproject.toml
├── uv.lock
├── .env.example
├── .gitignore
├── src/
│   └── reverb_mcp/
│       ├── __init__.py
│       ├── exceptions.py        # project base exception + derived exceptions
│       ├── config.py            # env var loading via python-dotenv
│       ├── client.py            # HTTP client wrapper
│       ├── server.py            # MCP server entry point
│       ├── utils/
│       │   ├── __init__.py
│       │   ├── errors.py
│       │   ├── rate_limiter.py
│       │   ├── pagination.py
│       │   └── cache.py
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── reference.py
│       │   ├── pricing.py
│       │   ├── listings.py
│       │   ├── orders.py
│       │   ├── negotiations.py
│       │   ├── shop.py
│       │   └── payments.py
│       ├── resources/
│       │   └── __init__.py
│       └── prompts/
│           ├── __init__.py
│           └── templates.py
└── tests/
    ├── __init__.py
    ├── conftest.py              # shared fixtures, mock client setup
    ├── fixtures/
    │   └── *.json               # mock API response payloads
    ├── unit/
    │   ├── __init__.py
    │   └── test_*.py            # one per utils/ module
    └── tools/
        ├── __init__.py
        └── test_*.py            # one per tools/ module
```

Key points:

- Use `--lib` flag — plain `uv init` creates a flat layout without `src/`
- Every directory with `.py` files needs an `__init__.py`
- Package name uses underscores (`reverb_mcp`), project name uses hyphens (`reverb-mcp-server`)
- `server.py` is the MCP entry point — configure `[project.scripts]` in `pyproject.toml` to point here

## uv Commands

```bash
# Initialize project (--lib for src/ layout)
uv init --lib reverb-mcp-server

# Add dependencies
uv add "mcp[cli]"
uv add requests python-dotenv

# Add dev dependencies
uv add --group dev mypy pytest pytest-cov pytest-mock ruff types-requests

# Run project commands
uv run <command>

# MCP development
uv run mcp dev server.py          # test with MCP Inspector
uv run mcp install server.py      # install to Claude Desktop
```

## Build Order

Follow this sequence. Every step uses TDD: write a failing test, make it pass, refactor, then move on.

1. **Scaffold** — `uv init --lib`, `pyproject.toml`, directory tree, `.env.example`, all `__init__.py` files. Run `uv sync`.
2. **config.py** — Load `.env` via `python-dotenv`. Export `REVERB_API_TOKEN`, `REVERB_ENV`, `BASE_URL`, `SEARCH_CACHE_TTL_MINUTES`, `MY_LISTINGS_CACHE_TTL_MINUTES`, `SEARCH_MAX_RESULTS`, `LOG_LEVEL`.
3. **utils/** — `errors.py`, `rate_limiter.py`, `pagination.py`, `cache.py`. Test-first for each module.
4. **client.py** — `ReverbClient` class. Test-first.
5. **tools/reference.py** — Categories, conditions, regions, currencies. Test-first.
6. **tools/pricing.py** — search_listings, search_sold_listings, get_price_guide. Unit tests first, then integration tests.
7. **tools/listings.py** — All listing CRUD tools. Unit tests first, then integration tests.
8. **tools/orders.py** — Order retrieval and shipping tools. Unit tests first, then integration tests.
9. **tools/negotiations.py** — Offer tools. Test-first.
10. **tools/shop.py** — Messages, feedback, vacation. Test-first.
11. **tools/payments.py** — Payouts, order payments. Test-first.
12. **resources/** — Shop profile and cached reference data as MCP resources.
13. **prompts/templates.py** — Four prompt templates.
14. **server.py** — Wire all tools, resources, prompts. Support `--transport stdio|sse` CLI flag.
15. **skill/** — Write SKILL.md and all reference docs.
16. Verify all checks pass: `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy src/`, `uv run pytest -m "not integration"`.

## pyproject.toml

Configure these tool sections beyond `[project]` and `[dependency-groups]`:

- **ruff:** `target-version`, `line-length`, `lint.select`/`ignore`, `per-file-ignores` (relax rules in `tests/`), `format.quote-style`
- **mypy:** `python_version`, `strict = true`, `warn_return_any`, `warn_unreachable`, `disallow_untyped_defs`
- **pytest:** `testpaths = ["tests"]`, custom markers for integration tests, `addopts` with `--cov` and `--cov-fail-under`

## Tooling

- Linter/formatter: `uv run ruff check . && uv run ruff format .` before committing
- Type checker: `uv run mypy --strict src/` — all code must pass
- Tests: `uv run pytest` — do not reduce coverage below threshold
- Never disable ruff or mypy rules without a comment explaining why

```bash
# Lint and format
uv run ruff check .
uv run ruff format .

# Type check
uv run mypy src/

# Unit tests only
uv run pytest -m "not integration"

# Integration tests (requires REVERB_API_TOKEN + REVERB_ENV=sandbox in .env)
uv run pytest -m integration

# All checks (run before every commit)
uv run ruff check . && uv run ruff format --check . && uv run mypy src/ && uv run pytest -m "not integration"
```

## Patterns

- **EAFP over LBYL** — prefer `try/except` over pre-condition checks
- Use `itertools` and `functools` before writing manual loops
- Prefer **generators** over building intermediate lists
- Prefer `Protocol` over `ABC` for structural typing
- Prefer `dataclasses` or `TypedDict` over plain dicts for structured data
- Prefer `Enum` over string literals for fixed sets of values
- Use keyword-only args or enums instead of boolean positional arguments
- Raise specific exceptions — never `raise Exception(...)`
- Define custom exceptions per domain; inherit from a project base exception
- No `print()` for logging — use the `logging` module
- Use `async/await` for I/O-bound operations
- Use context managers for resource cleanup
- Return structured data (TypedDict/dataclass) over plain dicts
- Validate inputs early — provide clear error messages
- Log to stderr (or use MCP Context logging) to avoid stdout pollution

## Git Workflow

- Never push directly to main. No exceptions.
- Every change gets its own branch and PR. Even small fixes, doc updates, or single-file changes.
- Create the feature branch before modifying any files. Always `git checkout -b <branch>` first, then start making changes.
- Do not add unrelated commits to an existing PR's branch — open a separate PR instead.
- Branch naming: `claude/<short-description>` or `<username>/<short-description>`
- Commits: conventional commits (`feat:`, `fix:`, `chore:`, etc.)

## Conventions

- All code passes `mypy --strict`. No `# type: ignore` without a comment explaining why.
- All code passes `ruff check` and `ruff format`.
- `from __future__ import annotations` at the top of every file.
- Use `TypedDict` for Reverb API response shapes. Use `dataclass` for internal domain objects.
- Use `TYPE_CHECKING` guard for imports only needed by mypy.
- Prefer `Protocol` for interfaces consumed by tools (e.g., the HTTP client).
- Prefer `Enum` for fixed value sets (order statuses, listing states, shipping methods).
- Use keyword-only args for any function with more than 2 parameters.
- Docstrings on all public functions and classes. Single-line for simple functions, Google-style for complex ones.
- No bare `except:`. Catch specific exceptions. Define a `ReverbMCPError` base exception; derive `ReverbAPIError`, `ReverbAuthError`, `ReverbRateLimitError`, `ReverbValidationError`.
- Log via `logging` stdlib. Logger name = module name. No `print()`.
- Constants in UPPER_SNAKE_CASE.
- Private helpers prefixed with `_`.
- Error handling: MCP tools convert API errors to user-friendly messages (401 = token expired, 429 = rate limited).
- Environment variables: loaded via `python-dotenv`; document all vars in `.env.example`.
- Tests: mirror source layout under `tests/`; one test file per source module.
- Never disable ruff or mypy rules without a comment explaining why.

## Config Pattern

- Load `.env` via `python-dotenv` in a `config.py` module
- Required vars: `os.environ["KEY"]` — fail fast with `KeyError` if missing
- Optional vars: `os.getenv("KEY", "default")` — always provide a sensible default
- Document all env vars in `.env.example`

## Exception Hierarchy

- Define a project base exception (e.g., `ReverbMCPError(Exception)`)
- Derive specific exceptions: `ReverbAuthError`, `ReverbRateLimitError`, `ReverbValidationError`, `ReverbAPIError`
- Exceptions carry a `message` and optional `details: dict`
- Tool handlers catch these and convert to structured error responses

## MCP Patterns

- Use `@mcp.tool()` decorator — docstrings become tool descriptions, type hints generate schemas
- Use `@mcp.resource()` for read-only data; URI templates (`"resource://{param}"`) for dynamic resources
- Use `@mcp.prompt()` for prompt templates — return strings or Message lists
- Transport: `stdio` (default, local) or `streamable-http` (remote)
- Use MCP Context for logging, progress reporting, and notifications
- Use lifespan management for shared resources (DB connections, HTTP sessions)
- Tools return a structured `ToolResult` (`TypedDict` with `success`, `data`, `error`) — not raw API responses
- Normalize HTTP errors with `match/case` on status code (401 → auth, 404 → not found, 422 → validation, 429 → rate limited, 5xx → server error)
- Validate required params before making API calls — return error result on validation failure, never let a bad request hit the API

## HTTP Client Pattern

- Wrap `requests.Session` with default headers (auth, content-type, accept)
- Expose `get`, `post`, `put`, `delete` methods taking relative paths
- All calls go through a rate limiter (exponential backoff with jitter, retry only on 429)
- On non-2xx, raise the appropriate project exception — let tool handlers convert to `ToolResult`
- Return `dict[str, Any]` from `response.json()`

## Common Utils

- **Rate limiter:** exponential backoff (initial 1s, double each attempt, cap 60s) with jitter (`random.uniform(0, backoff * 0.5)`). Only retry 429s.
- **Pagination:** follow HAL-style `_links.next.href` to accumulate all pages. Respect rate limiter between pages.
- **TTL cache:** dict-based, store `(value, expiry_timestamp)` tuples. `get` returns `None` on miss or expiry. No external dependencies.

## Reverb API Reference

### Base URLs

- Production: `https://api.reverb.com/api`
- Sandbox: `https://sandbox.reverb.com/api`

### Required Headers (every request)

```text
Authorization: Bearer {token}
Content-Type: application/hal+json
Accept: application/hal+json
Accept-Version: 3.0
```

### Authentication

Personal Access Tokens. Non-expiring. User generates at Reverb > My Profile > API & Integrations. Required scopes: `public`, `read_listings`, `write_listings`, `read_orders`, `write_orders`.

### Rate Limiting

Reverb returns `429` when throttled. No documented numeric limit — be conservative.

### Pagination

HAL-style. Responses include `_links.next.href` and `_links.prev.href` when more pages exist. Follow `_links.next` only within the configured API origin. Reject redirects. If absent, you are on the last page.

### Condition UUIDs

| Condition | UUID |
|---|---|
| Non Functioning | `fbf35668-96a0-4baa-bcde-ab18d6b1b329` |
| Poor | `6a9dfcad-600b-46c8-9e08-ce6e5057921e` |
| Fair | `98777886-76d0-44c8-865e-bb40e669e934` |
| Good | `f7a3f48c-972a-44c6-b01a-0cd27488d3f6` |
| Very Good | `ae4d9114-1bd7-4ec5-a4ba-6653af5ac84d` |
| Excellent | `df268ad1-c462-4ba6-b6db-e007e23922ea` |
| Mint | `ac5b9c1e-dc78-466d-b0b3-7cf712967a48` |
| Mint (with inventory) | `6db7df88-293b-4017-a1c1-cdb5e599fa1a` |
| B-Stock | `9225283f-60c2-4413-ad18-1f5eba7a856f` |
| Brand New | `7c3f45de-2ae0-4c81-8400-fdb6b1d74890` |

### Order Statuses

`unpaid`, `payment_pending`, `pending_review`, `blocked`, `paid`, `shipped`, `picked_up`, `received`, `refunded`, `cancelled`

## config.py

Load all settings from `.env` via `python-dotenv`. Fail fast with `KeyError` if `REVERB_API_TOKEN` is missing.

```python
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
SEARCH_CACHE_TTL_MINUTES: int = int(os.getenv("SEARCH_CACHE_TTL_MINUTES", "15"))
MY_LISTINGS_CACHE_TTL_MINUTES: int = int(os.getenv("MY_LISTINGS_CACHE_TTL_MINUTES", "2"))
SEARCH_MAX_RESULTS: int = int(os.getenv("SEARCH_MAX_RESULTS", "100"))
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "info")
```

## client.py — ReverbClient

Single class wrapping `requests.Session`.

- Constructor: set default headers (Authorization, Content-Type, Accept, Accept-Version). Store `base_url` from config.
- Methods: `get`, `post`, `put`, `delete`. Each takes a path (relative to base_url), optional `params` dict, optional `json` body dict.
- Use five-second connect and thirty-second read timeouts. Every HTTP call goes through `rate_limiter.retry_with_backoff`.
- On non-2xx response, pass through `errors.normalize_error`.
- Return an empty dict for successful writes without a body, otherwise return the JSON response.

Do not add convenience methods for specific endpoints here. Those belong in `tools/`.

## utils/

### errors.py

Define these types:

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

Implement `normalize_error(response: requests.Response) -> ToolResult` using `match/case`:

- `401` → code `"auth_error"`, message tells user to check token
- `404` → code `"not_found"`
- `422` → code `"validation_error"`, extract field-level messages from response body
- `429` → code `"rate_limited"` (only reached if retries exhausted)
- `>= 500` → code `"server_error"`

Implement `success_result(data: dict[str, Any]) -> ToolResult` helper.

### rate_limiter.py

Implement `retry_with_backoff(request_fn: Callable[[], Response], max_retries: int = 5) -> Response`.

- Exponential backoff: initial 1s, doubles each attempt, cap at 60s.
- Add jitter: `random.uniform(0, backoff * 0.5)`.
- Only retry on `429`. All other status codes return immediately.
- After max retries exhausted, return the last response (let `errors.py` handle it).

### pagination.py

Implement `paginate_all(client: ReverbClient, path: str, params: dict, result_key: str) -> list[dict[str, Any]]`.

- Fetch first page.
- While `_links.next.href` exists, fetch next page.
- Accumulate items from `response[result_key]` across all pages.
- Respect rate limiter between pages.

### cache.py

Implement `TTLCache` class.

- `dict`-based, no external dependencies.
- `get(key: str) -> Any | None` — returns `None` if missing or expired.
- `set(key: str, value: Any, ttl_seconds: int) -> None`
- `invalidate(key: str) -> None`
- Store `(value, expiry_timestamp)` tuples.

## MCP Tools

Every tool function lives in `tools/` and returns `ToolResult`. Each tool receives a `ReverbClient` instance (injected by server.py). Validate required params before making API calls — return error `ToolResult` on validation failure, never let a bad request hit the API.

### tools/listings.py

| Tool | HTTP | Endpoint | Required Params | Optional Params |
|---|---|---|---|---|
| `create_listing` | POST | `/listings` | `make`, `model`, `condition_uuid`, `price_amount`, `price_currency` | `category_uuids`, `description`, `photos`, `shipping_profile_id`, `sku`, `year`, `finish`, `offers_enabled`, `has_inventory`, `inventory`, `videos`, `upc`, `upc_does_not_apply` |
| `update_listing` | PUT | `/listings/{listing_id}` | `listing_id` | all create params |
| `publish_listing` | PUT | `/listings/{listing_id}` | `listing_id` | — (sends `{"publish": "true"}`) |
| `end_listing` | PUT | `/my/listings/{listing_id}/state/end` | `listing_id`, `reason` (`not_sold` or `reverb_sale`) | — |
| `get_listing` | GET | `/listings/{listing_id}` | `listing_id` | — |
| `find_my_listings` | GET | `/my/listings` | — | `sku`, `state` (all/live/draft/ended), `query`, `page`, `per_page` |
| `delete_draft` | DELETE | `/listings/{listing_id}` | `listing_id` | — |
| `update_listing_images` | PUT | `/listings/{listing_id}` | `listing_id`, `photos` (list of URLs) | `photo_upload_method` (`override_position` to reorder) |
| `delete_listing_image` | DELETE | `/listings/{listing_id}/images/{image_id}` | `listing_id`, `image_id` | — |
| `bump_listing` | POST | `/my/listings/{listing_id}/bump` | `listing_id` | — |
| `create_sale` | POST | `/my/listings/{listing_id}/sales` | `listing_id` | `percentage`, `sale_price` |
| `send_direct_offer` | POST | from `_links` | `listing_id`, `price` | `shipping` |

Create and update responses can nest the returned object under `listing`. Retain its ID and report warnings.

When building the create/update payload:

- Wrap `price_amount` and `price_currency` into `{"price": {"amount": "...", "currency": "..."}}`.
- Wrap `condition_uuid` into `{"condition": {"uuid": "..."}}`.
- Wrap `category_uuids` into `{"categories": [{"uuid": "..."}, ...]}`.
- Pass `photos` as a flat list of URL strings.
- Pass `videos` as `[{"link": "..."}]`.

### tools/orders.py

| Tool | HTTP | Endpoint | Required Params | Optional Params |
|---|---|---|---|---|
| `get_orders` | GET | `/my/orders/selling/all` | — | `updated_start_date`, `updated_end_date` (ISO8601), `page`, `per_page` |
| `get_orders_awaiting_shipment` | GET | `/my/orders/selling/awaiting_shipment` | — | `page`, `per_page` |
| `get_order` | GET | `/my/orders/selling/{order_id}` | `order_id` | — |
| `ship_order` | POST | `/my/orders/selling/{order_id}/ship` | `order_id`, `provider`, `tracking_number` | `send_notification` (bool, emails buyer) |
| `mark_picked_up` | POST | `/my/orders/selling/{order_id}/mark_picked_up` | `order_id` | — |

### tools/negotiations.py

| Tool | HTTP | Endpoint | Required Params | Optional Params |
|---|---|---|---|---|
| `get_negotiations` | GET | `/my/negotiations` | — | `page`, `per_page` |
| `respond_to_offer` | POST/PUT | from negotiation `_links` | `negotiation_id`, `action` (`accept`/`reject`/`counter`) | `counter_price` (required if action is `counter`) |

### tools/pricing.py

| Tool | HTTP | Endpoint | Required Params | Optional Params |
|---|---|---|---|---|
| `search_listings` | GET | `/listings` | `query` | `category_uuid`, `condition`, `price_min`, `price_max`, `make`, `model`, `year`, `sort` (price_asc/price_desc/date), `state` (live/sold), `page`, `per_page` |
| `search_sold_listings` | GET | `/listings` | `query` | same as above, `state` forced to `sold` |
| `get_price_guide` | GET | `/comparison_shopping` | `query` | — |

`search_sold_listings` is a convenience wrapper around `search_listings` that forces `state=sold`. Implement it by calling `search_listings` internally.

### tools/shop.py

| Tool | HTTP | Endpoint | Required Params | Optional Params |
|---|---|---|---|---|
| `get_shop` | GET | `/shop` | — | — |
| `enable_vacation_mode` | POST | `/shop/vacation` | — | — |
| `disable_vacation_mode` | DELETE | `/shop/vacation` | — | — |
| `get_vacation_status` | GET | `/shop/vacation` | — | — |
| `get_messages` | GET | `/my/conversations` | — | `unread_only` (bool), `page`, `per_page` |
| `reply_to_message` | POST | `/my/conversations/{conversation_id}/messages` | `conversation_id`, `body` | — |
| `mark_message_read` | PUT | `/my/conversations/{conversation_id}` | `conversation_id` | — (sends `{"read": true}`) |
| `get_feedback_received` | GET | `/my/feedback/received` | — | `page`, `per_page` |
| `get_feedback_sent` | GET | `/my/feedback/sent` | — | `page`, `per_page` |
| `leave_feedback` | POST | `/orders/{order_id}/feedback/buyer` | `order_id`, `rating` (1-5), `message` | — |

### tools/payments.py

| Tool | HTTP | Endpoint | Required Params | Optional Params |
|---|---|---|---|---|
| `get_payouts` | GET | `/my/payouts` | — | `created_start_date`, `created_end_date` (ISO8601), `page`, `per_page` |
| `get_payout_line_items` | GET | `/my/payouts/{payout_id}/line_items` | `payout_id` | `page`, `per_page` |
| `get_order_payments` | GET | `/my/payments/selling` | `order_id` | — |

### tools/reference.py

| Tool | HTTP | Endpoint |
|---|---|---|
| `get_categories` | GET | `/categories/flat` |
| `get_listing_conditions` | GET | `/listing_conditions` |
| `get_shipping_regions` | GET | `/shipping/regions` |
| `get_currencies` | GET | `/currencies/listing` |

All reference tools should check `TTLCache` first, fetch only on miss/expiry.

## MCP Resources

Expose as read-only MCP resources via `resources/list` and `resources/read`:

| URI | Source | Cache |
|---|---|---|
| `reverb://shop/profile` | `GET /shop` | 1 hour |
| `reverb://reference/conditions` | `GET /listing_conditions` | 24 hours |
| `reverb://reference/categories` | `GET /categories/flat` | 24 hours |
| `reverb://reference/shipping-regions` | `GET /shipping/regions` | 24 hours |

## MCP Prompts

Register six prompts via `prompts/list`:

### `price_my_item`

Arguments: `make` (string, required), `model` (string, required), `condition` (string, optional).
Body: instruct the model to call `search_sold_listings`, `get_price_guide`, and `search_listings` (state=live), then compute median sold price, count competition, and recommend a list price 5-10% above median accounting for ~7.7% total fees.

### `create_optimized_listing`

Arguments: `make`, `model`, `condition`, `price` (all required).
Body: instruct the model to look up category UUIDs and condition UUID, build a keyword-rich title (Brand + Model + Specs + Finish + Year, max 80 chars), draft a structured description (What / Condition / Included / Shipping), create the listing as draft, then confirm with user before publishing.

### `daily_seller_dashboard`

Arguments: none.
Body: instruct the model to call `get_orders_awaiting_shipment`, `get_negotiations`, and `get_messages`, then summarize action items: orders to ship (flag any past 1-business-day SLA), offers to respond to, unread messages.

### `competitive_analysis`

Arguments: `make` (required), `model` (required).
Body: instruct the model to search active and sold listings, compute price distribution, count active competitors, note average days-on-market, and produce a positioning recommendation.

### `find_arbitrage_deals`

Arguments: `query` (string, optional), `category_uuid` (string, optional), `max_price` (string, optional), `condition` (string, optional), `min_discount_pct` (string, optional, default "15").
Body: instruct the model to call `find_deals` with the provided filters, then present results ranked by estimated profit. At least one of `query` or `category_uuid` is required.

### `scan_my_listings_for_underpricing`

Arguments: `category` (string, optional), `min_gap_pct` (string, optional, default "10").
Body: instruct the model to call `find_my_listings` (state=live), run sold comps per unique make+model, flag any listing priced more than `min_gap_pct`% below median sold, and suggest a reprice for each flagged item.

## server.py

- Use `FastMCP` from `mcp.server.fastmcp`. Create the server instance with `mcp = FastMCP("reverb-mcp-server", lifespan=_lifespan)`.
- Use `@mcp.tool()` decorator — docstrings become tool descriptions, type hints generate input schemas automatically.
- Use `@mcp.resource()` decorator for read-only resources.
- Use `@mcp.prompt()` decorator for prompt templates — return plain strings.
- Use an `asynccontextmanager` lifespan to instantiate `ReverbClient` at startup and share it via a module-level `_get_client()` helper.
- Entry point: `def main() -> None:` — calls `mcp.run()` (handles stdio transport by default).

## Testing

**You MUST follow test-driven development (TDD). No exceptions.** Do not write feature code until a failing test exists for it.

### TDD Workflow (red-green-refactor)

1. **Red — write the test first.** Before touching any feature code, write a test for the behavior you are about to implement. Run `uv run pytest` and confirm the new test **fails**. If it passes, the test is not testing anything new.
2. **Green — make it pass.** Write the minimum feature code to make the failing test pass. Run `uv run pytest` and confirm **all tests pass**.
3. **Refactor — clean up.** Improve the code (feature or test) while keeping all tests green. Run `uv run pytest` after every change.

### When to Run Tests

- **Before starting work** — run the full suite to confirm a clean baseline.
- **After writing each failing test** — confirm it actually fails.
- **After writing feature code** — confirm the test now passes and nothing else broke.
- **After refactoring** — confirm tests still pass.
- **Before committing** — final full check, no exceptions.

```bash
uv run pytest
```

### Test Structure

- Every tool module gets a corresponding test file in `tests/tools/`.
- Every util module gets a corresponding test file in `tests/unit/`.
- Use `pytest-mock`'s `mocker.patch` to mock `ReverbClient` methods. Never make real HTTP calls in unit tests.
- Store mock response payloads as `.json` files in `tests/fixtures/`. Load them in `conftest.py` as fixtures.
- All test functions fully typed with return annotation `-> None`.

### conftest.py Fixtures

- `mock_client` — a `ReverbClient` with mocked `requests.Session`
- `listing_response` — loads `tests/fixtures/listing.json`
- `order_response` — loads `tests/fixtures/order.json`
- `sold_listings_response` — loads `tests/fixtures/sold_listings.json`

### Required Unit Tests

Test each tool with at minimum:

1. Success case — mock a valid API response, assert `result["success"] is True` and key data fields present.
2. Missing required param — assert `result["success"] is False` and error message names the missing field.
3. API error — mock a 422/404/500 response, assert error is normalized correctly.

Test rate_limiter:

1. No retry needed (200 response) — assert `time.sleep` not called.
2. Single 429 then 200 — assert one `time.sleep` with correct backoff range.
3. Max retries exhausted — assert 5 sleeps, final response returned.

Test pagination:

1. Single page (no `_links.next`) — returns items from one response.
2. Multi-page — mock 3 pages with `_links.next`, assert all items accumulated.

Test cache:

1. Set + get within TTL — returns value.
2. Get after TTL expiry — returns None.
3. Invalidate — returns None after invalidation.

### Integration Tests

Mark all with `@pytest.mark.integration`. These require both REVERB_ENV=sandbox and the sandbox API URL. Check the environment and URL again for every integration client. Unit tests must restore configuration and never reload shared settings in place.

- `test_listings.py` — create draft, update it, fetch it, end it, delete it. Full lifecycle.
- `test_orders.py` — fetch orders (read-only, cannot create orders via API).
- `test_pricing.py` — search listings, search sold, fetch price guide.
- `test_reference.py` — fetch categories, conditions, regions, currencies.

### Coverage

- 80% minimum enforced via `--cov-fail-under=80`.
- Target 90%+ on `client.py` and `utils/`.
- Integration tests excluded from coverage calculation in CI.

## Keeping Docs Current

When making changes that affect project structure, MCP tools, CLI commands, env vars, or workflows:

- Update this file (`AGENTS.md`) to reflect the new state — add/remove tools, update the project structure tree, revise conventions.
- Update skills (`skill/reverb-reseller/`) if MCP tools are added, removed, or changed — skills reference tool names and signatures, so they must stay in sync.

## Reverb API Pitfalls

Encode these into tool implementations and the skill:

- `find_my_listings` without `state=all` only returns live listings. Always default to `state=all`.
- Setting `inventory=0` on any listing ends it immediately regardless of other flags.
- Shipping profiles cannot be created or modified via API. They must be set up manually at reverb.com/my/selling/shipping_rates. The API can only assign existing profiles to listings via `shipping_profile_id`.
- Ending a listing with `reason=reverb_sale` incurs a selling fee on the monthly bill.
- Photos are ordered by array position. First URL in the array = hero image on the listing.
- `year` field accepts fuzzy input: "1980s", "1979-1981", "mid 80s", "1959".
- Make and model are required for a draft to exist. If not provided, Reverb tries to guess from the title and falls back to "Unknown" (which blocks publishing).
- `publish=true` can be included in the initial POST to skip the draft step.
- B-Stock and Mint (with inventory) conditions require account-level eligibility.
- Only drafts can be deleted. Published listings (even if ended) cannot be deleted via API.
- Only Brand New, B-Stock, and Mint (with inventory) conditions support `inventory` > 1. Used conditions (Excellent, Good, etc.) are one-of-a-kind items.
- Use `photo_upload_method: "override_position"` when reordering images via PUT; without it, new photos are appended.
- To purchase your own listings in sandbox for testing, you must use a separate sandbox account.

## Skill: reverb-reseller

Write a SKILL.md and four reference files in `skill/reverb-reseller/`.

### SKILL.md Frontmatter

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

### SKILL.md Body Sections

**Section 1: Overview** — Tool groups available (listings, orders, pricing, shop, payments). Auth prerequisite. Sandbox vs production.

**Section 2: Pricing Workflow** — Step-by-step:

1. Get make, model, condition, notable features from user.
2. `search_sold_listings` for recent sold prices.
3. `get_price_guide` for estimated value range.
4. `search_listings` (state=live) for current competition.
5. Compute median of last 10 sold. Count competing listings.
6. Recommend: median + 5-10% (room for offers). Factor ~7.7% fees (5% selling + 2.7% processing). Adjust for discontinued/rare (upper quartile) or successor-exists (lower quartile).
7. Read `references/pricing_strategy.md` for edge cases.

**Section 3: Listing Creation Workflow** — Gather info, resolve category/condition UUIDs, build optimized title and description, create as draft, confirm with user, then publish. Read `references/listing_optimization.md` for best practices.

**Section 4: Daily Seller Ops** — Fetch awaiting shipment + negotiations + messages. Summarize action items. Flag overdue shipments (>1 business day) and stale messages (>4 hours).

**Section 5: Offer Handling** — Look up listing price, run sold comps, apply decision framework: >=85% ask and >=median sold = accept; 70-85% = counter at 90%; <70% = reject. Adjust thresholds down 5% if listed >30 days.

**Section 6: Post-Sale** — After shipping: save tracking, message buyer. After delivery: leave feedback. Log sale data for taxes (price, fees breakdown, net payout).

**Section 7: Tool Quick Reference** — Most-used tools with required params.

**Section 8: Pitfalls** — The list from the "Reverb API Pitfalls" section above.

### references/pricing_strategy.md

- Median vs mean, outlier filtering.
- Condition multipliers: Mint ~1.15x median, Good ~0.85x.
- Seasonal timing: Nov-Dec peak, post-NAMM January dip.
- Discontinued/vintage premiums vs new-model depreciation.
- Fee math: `net = sale_price - (sale_price * 0.05) - (total * 0.027) - shipping_label_fee`.
- "Free shipping" strategy: bake shipping into price, improves conversion.
- Bumps vs price drops vs sales: when to use each.

### references/listing_optimization.md

- Title formula: `[Brand] [Model] [Variant] [Color/Finish] [Year]` — max ~80 chars.
- Description structure: What / Condition / Included / Shipping.
- Photo rules: minimum 5, hero shot first, serial number, blemish close-ups.
- Category-specific tips: synths (firmware, presets), interfaces (driver compat), monitors (weight/local pickup), software (license transferability), vintage (provenance, recap history, service records).
- Enable offers by default.
- Use shipping profiles over inline rates.
- Set SKU on every listing.

### references/api_tool_reference.md

- Full param table for every MCP tool (copy from the tool tables above).
- Example payloads.
- Condition UUID lookup table.

### references/condition_guide.md

- Full condition scale with UUIDs.
- Real-world-to-Reverb condition mapping guidance.
- B-Stock / Mint (with inventory) eligibility note.
- Photography guidance per condition tier.

## .env.example

```env
REVERB_API_TOKEN=your_personal_access_token
REVERB_ENV=production
SEARCH_CACHE_TTL_MINUTES=15
MY_LISTINGS_CACHE_TTL_MINUTES=2
SEARCH_MAX_RESULTS=100
LOG_LEVEL=info
```
