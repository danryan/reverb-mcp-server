# Code Review Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Address all issues found in code review: add `load_dotenv()` to config.py, config cleanup, robust logging, fix client match/case, fix server handler signatures, dedup `_slim_listing`, add missing fixture, implement `send_direct_offer`.

**Architecture:** Nine sequential tasks touching config, client, server handlers, tool modules, and tests. Tasks 1-3 are config/infra cleanup. Tasks 4-6 are bug fixes. Tasks 7-9 are quality and feature work.

**Tech Stack:** Python 3.11, uv, FastMCP, pytest, mypy --strict, ruff

---

## Task 1: Add load\_dotenv() to config.py

**Files:**

- Modify: `src/reverb_mcp/config.py`

`load_dotenv()` exists in `tests/conftest.py` but was never added to `config.py`. This means `.env` files are never loaded at runtime. `load_dotenv()` is a no-op when no `.env` file is present (e.g., when installed via uvx), so it is safe to always call it. It enables local development workflows without changing installed behavior.

- [ ] **Step 1: Add load\_dotenv() to config.py**

Replace `src/reverb_mcp/config.py` with:

```python
from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

REVERB_API_TOKEN: str = os.environ["REVERB_API_TOKEN"]
REVERB_ENV: str = os.getenv("REVERB_ENV", "production")
BASE_URL: str = "https://sandbox.reverb.com/api" if REVERB_ENV == "sandbox" else "https://api.reverb.com/api"
RATE_LIMIT_RPS: int = int(os.getenv("RATE_LIMIT_RPS", "2"))
CACHE_TTL_HOURS: int = int(os.getenv("CACHE_TTL_HOURS", "24"))
SEARCH_CACHE_TTL_MINUTES: int = int(os.getenv("SEARCH_CACHE_TTL_MINUTES", "15"))
MY_LISTINGS_CACHE_TTL_MINUTES: int = int(os.getenv("MY_LISTINGS_CACHE_TTL_MINUTES", "2"))
SEARCH_MAX_RESULTS: int = int(os.getenv("SEARCH_MAX_RESULTS", "100"))
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "info")
```

- [ ] **Step 2: Run tests to confirm nothing broke**

```bash
uv run pytest -m "not integration" -q
```

Expected: all tests pass. Config tests use `patch.dict("os.environ", ...)` with `clear=True`, so `load_dotenv()` is a no-op in that context.

- [ ] **Step 3: Commit**

```bash
git add src/reverb_mcp/config.py
git commit -m "fix: add load_dotenv() to config.py for local dev support"
```

---

## Task 2: Config cleanup - remove RATE\_LIMIT\_RPS and CACHE\_TTL\_HOURS

**Files:**

- Modify: `src/reverb_mcp/config.py`
- Modify: `tests/unit/test_config.py`
- Modify: `.env.example`
- Modify: `AGENTS.md`

`RATE_LIMIT_RPS` is loaded but never consumed (rate limiting uses backoff, not RPS). `CACHE_TTL_HOURS` is loaded but `reference.py` uses its own `_CACHE_TTL_SECONDS` constant. Both vars are dead config. Remove them and open a GH issue for future RPS limiting work.

- [ ] **Step 1: Update test\_config.py - remove RATE\_LIMIT\_RPS and CACHE\_TTL\_HOURS assertions**

In `tests/unit/test_config.py`, replace `test_default_values` and `test_custom_values`:

```python
def test_default_values(self) -> None:
    env = {"REVERB_API_TOKEN": "tok"}
    with patch.dict("os.environ", env, clear=True):
        from importlib import reload

        import reverb_mcp.config as config_mod

        reload(config_mod)
        assert config_mod.LOG_LEVEL == "info"

def test_custom_log_level(self) -> None:
    env = {"REVERB_API_TOKEN": "tok", "LOG_LEVEL": "debug"}
    with patch.dict("os.environ", env, clear=True):
        from importlib import reload

        import reverb_mcp.config as config_mod

        reload(config_mod)
        assert config_mod.LOG_LEVEL == "debug"
```

- [ ] **Step 2: Run tests to confirm the old assertions are gone**

```bash
uv run pytest tests/unit/test_config.py -v
```

Expected: tests that referenced `RATE_LIMIT_RPS` or `CACHE_TTL_HOURS` are removed; remaining tests still pass.

- [ ] **Step 3: Remove RATE\_LIMIT\_RPS and CACHE\_TTL\_HOURS from config.py**

Replace `src/reverb_mcp/config.py` with:

```python
from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

REVERB_API_TOKEN: str = os.environ["REVERB_API_TOKEN"]
REVERB_ENV: str = os.getenv("REVERB_ENV", "production")
BASE_URL: str = "https://sandbox.reverb.com/api" if REVERB_ENV == "sandbox" else "https://api.reverb.com/api"
SEARCH_CACHE_TTL_MINUTES: int = int(os.getenv("SEARCH_CACHE_TTL_MINUTES", "15"))
MY_LISTINGS_CACHE_TTL_MINUTES: int = int(os.getenv("MY_LISTINGS_CACHE_TTL_MINUTES", "2"))
SEARCH_MAX_RESULTS: int = int(os.getenv("SEARCH_MAX_RESULTS", "100"))
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "info")
```

- [ ] **Step 4: Update .env.example**

Remove `RATE_LIMIT_RPS=2` and `CACHE_TTL_HOURS=24` lines. Final file:

```text
REVERB_API_TOKEN=your_personal_access_token
REVERB_ENV=production
SEARCH_CACHE_TTL_MINUTES=15
MY_LISTINGS_CACHE_TTL_MINUTES=2
SEARCH_MAX_RESULTS=100
LOG_LEVEL=info
```

- [ ] **Step 5: Update AGENTS.md config.py section**

Find the `## config.py` section in `AGENTS.md` and update the code block to remove `RATE_LIMIT_RPS` and `CACHE_TTL_HOURS`. Also update the `.env.example` section to match.

- [ ] **Step 6: Run tests to confirm all pass**

```bash
uv run pytest tests/unit/test_config.py -v
```

Expected: all config tests pass.

- [ ] **Step 7: Create GitHub issue for RATE\_LIMIT\_RPS**

```bash
gh issue create \
  --title "feat: implement per-second rate limiting (RATE_LIMIT_RPS)" \
  --body "The current rate limiter uses exponential backoff on 429 responses but does not enforce a proactive per-second request cap.

Add a token-bucket or leaky-bucket rate limiter to utils/rate_limiter.py that:
- Reads RATE_LIMIT_RPS from env (default 2)
- Throttles outgoing requests to that rate before hitting the API
- Works alongside the existing 429 backoff retry logic

Config var to restore in config.py: RATE_LIMIT_RPS: int = int(os.getenv('RATE_LIMIT_RPS', '2'))
And in .env.example: RATE_LIMIT_RPS=2"
```

- [ ] **Step 8: Commit**

```bash
git add src/reverb_mcp/config.py tests/unit/test_config.py .env.example AGENTS.md
git commit -m "chore: remove unused RATE_LIMIT_RPS and CACHE_TTL_HOURS config vars"
```

---

## Task 3: Robust logging setup

**Files:**

- Modify: `src/reverb_mcp/server.py`
- Modify: `tests/unit/test_server.py`

`LOG_LEVEL` is loaded from env but `logging.basicConfig` is never called, so the level has no effect. For a stdio MCP server, all logging must go to stderr to avoid polluting the stdout JSON-RPC stream.

- [ ] **Step 1: Write failing test for logging setup**

Add to `tests/unit/test_server.py` in `TestServerCreation`:

```python
def test_main_configures_logging(self) -> None:
    with (
        patch("reverb_mcp.server.mcp") as mock_mcp,
        patch("reverb_mcp.server._configure_logging") as mock_log,
    ):
        from reverb_mcp.server import main

        main()
        mock_log.assert_called_once()
        mock_mcp.run.assert_called_once()
```

- [ ] **Step 2: Run test to confirm it fails**

```bash
uv run pytest tests/unit/test_server.py::TestServerCreation::test_main_configures_logging -v
```

Expected: FAIL - `_configure_logging` does not exist yet.

- [ ] **Step 3: Implement \_configure\_logging in server.py**

Add before the `main()` function in `src/reverb_mcp/server.py`:

```python
def _configure_logging() -> None:
    """Configure stdlib logging for the MCP server.

    All output goes to stderr to avoid polluting the stdio JSON-RPC stream.
    Level is controlled by the LOG_LEVEL environment variable (default: info).
    """
    import sys

    from reverb_mcp import config

    level_name = config.LOG_LEVEL.upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        stream=sys.stderr,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
```

And update `main()`:

```python
def main() -> None:
    """CLI entry point for the MCP server."""
    _configure_logging()
    mcp.run()
```

- [ ] **Step 4: Run tests to confirm they pass**

```bash
uv run pytest tests/unit/test_server.py -v
```

Expected: all server tests pass including the new logging test.

- [ ] **Step 5: Run full type check and lint**

```bash
uv run mypy src/ && uv run ruff check .
```

Expected: clean.

- [ ] **Step 6: Commit**

```bash
git add src/reverb_mcp/server.py tests/unit/test_server.py
git commit -m "feat: add robust logging setup to MCP server entry point"
```

---

## Task 4: Fix client.py match/case style

**Files:**

- Modify: `src/reverb_mcp/client.py`

The `_raise_for_status` method uses `case s if s == _HTTP_UNAUTHORIZED` guard patterns instead of `case 401:` literal matching. The guard pattern is verbose, assigns an unused binding, and deviates from the "match/case on status code" convention. The named constant `_HTTP_SERVER_ERROR` must stay (used in the 5xx guard arm); the others can be removed.

- [ ] **Step 1: Run existing client tests to confirm baseline**

```bash
uv run pytest tests/unit/test_client.py -v
```

Expected: all pass.

- [ ] **Step 2: Update \_raise\_for\_status in client.py**

Remove the constants `_HTTP_UNAUTHORIZED`, `_HTTP_UNPROCESSABLE`, `_HTTP_TOO_MANY_REQUESTS` (keep `_HTTP_SERVER_ERROR`). Replace the `match status:` block:

```python
_HTTP_SERVER_ERROR = 500


class ReverbClient:
    ...

    def _raise_for_status(self, response: requests.Response) -> None:
        """Raise the appropriate exception for non-2xx responses."""
        if response.ok:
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
                raise ReverbAPIError(f"Reverb server error ({s}).")
            case _:
                raise ReverbAPIError(f"Unexpected HTTP {status}.")
```

- [ ] **Step 3: Run client tests and full suite**

```bash
uv run pytest tests/unit/test_client.py -v
uv run mypy src/ && uv run ruff check .
```

Expected: all pass, clean.

- [ ] **Step 4: Commit**

```bash
git add src/reverb_mcp/client.py
git commit -m "refactor: use literal case arms in client _raise_for_status match/case"
```

---

## Task 5: Fix server.py update\_listing and search\_sold\_listings handlers

**Files:**

- Modify: `src/reverb_mcp/server.py`
- Modify: `tests/unit/test_server.py`

Two server handler issues:

1. `update_listing` uses `**kwargs: Any` - MCP derives tool schemas from type hints, so `**kwargs` produces no schema and callers cannot discover accepted params.
2. `search_sold_listings` only accepts `query: str` - drops all optional filter params the underlying tool module supports.

- [ ] **Step 1: Write failing tests**

Add to `TestToolHandlers` in `tests/unit/test_server.py`:

```python
def test_update_listing_has_explicit_params(self) -> None:
    import inspect
    sig = inspect.signature(server_module.update_listing)
    # Must have explicit optional params, not **kwargs
    assert "price_amount" in sig.parameters
    assert "description" in sig.parameters
    assert "condition_uuid" in sig.parameters

def test_search_sold_listings_accepts_filters(self) -> None:
    import inspect
    sig = inspect.signature(server_module.search_sold_listings)
    assert "category_uuid" in sig.parameters
    assert "price_min" in sig.parameters
    assert "make" in sig.parameters
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
uv run pytest tests/unit/test_server.py::TestToolHandlers::test_update_listing_has_explicit_params tests/unit/test_server.py::TestToolHandlers::test_search_sold_listings_accepts_filters -v
```

Expected: FAIL.

- [ ] **Step 3: Fix update\_listing handler in server.py**

Replace the `update_listing` handler:

```python
@mcp.tool()
def update_listing(  # noqa: PLR0913
    listing_id: int,
    *,
    make: str | None = None,
    model: str | None = None,
    condition_uuid: str | None = None,
    price_amount: str | None = None,
    price_currency: str | None = None,
    category_uuids: list[str] | None = None,
    description: str | None = None,
    photos: list[str] | None = None,
    shipping_profile_id: int | None = None,
    sku: str | None = None,
    year: str | None = None,
    finish: str | None = None,
    offers_enabled: bool | None = None,
    has_inventory: bool | None = None,
    inventory: int | None = None,
    videos: list[str] | None = None,
    upc: str | None = None,
    upc_does_not_apply: bool | None = None,
) -> str:
    """Update an existing Reverb listing."""
    return json.dumps(
        listings.update_listing(
            _get_client(),
            listing_id=listing_id,
            make=make,
            model=model,
            condition_uuid=condition_uuid,
            price_amount=price_amount,
            price_currency=price_currency,
            category_uuids=category_uuids,
            description=description,
            photos=photos,
            shipping_profile_id=shipping_profile_id,
            sku=sku,
            year=year,
            finish=finish,
            offers_enabled=offers_enabled,
            has_inventory=has_inventory,
            inventory=inventory,
            videos=videos,
            upc=upc,
            upc_does_not_apply=upc_does_not_apply,
        )
    )
```

- [ ] **Step 4: Fix search\_sold\_listings handler in server.py**

Replace the `search_sold_listings` handler:

```python
@mcp.tool()
def search_sold_listings(  # noqa: PLR0913
    query: str,
    *,
    category_uuid: str | None = None,
    condition: str | None = None,
    price_min: str | None = None,
    price_max: str | None = None,
    make: str | None = None,
    model: str | None = None,
    year: str | None = None,
    sort: str | None = None,
    per_page: int | None = None,
) -> str:
    """Search recently sold listings. Convenience wrapper with state=sold forced."""
    return json.dumps(
        pricing.search_sold_listings(
            _get_client(),
            query=query,
            category_uuid=category_uuid,
            condition=condition,
            price_min=price_min,
            price_max=price_max,
            make=make,
            model=model,
            year=year,
            sort=sort,
            per_page=per_page,
        )
    )
```

- [ ] **Step 5: Run tests**

```bash
uv run pytest tests/unit/test_server.py -v
uv run mypy src/ && uv run ruff check .
```

Expected: all pass, clean.

- [ ] **Step 6: Commit**

```bash
git add src/reverb_mcp/server.py tests/unit/test_server.py
git commit -m "fix: expand update_listing and search_sold_listings server handler signatures"
```

---

## Task 6: Dedup \_slim\_listing helper

**Files:**

- Modify: `src/reverb_mcp/utils/__init__.py`
- Modify: `src/reverb_mcp/tools/listings.py`
- Modify: `src/reverb_mcp/tools/pricing.py`

`_slim_listing` is duplicated in `listings.py` and `pricing.py` with slightly different field sets (`sku` is present in listings but absent in pricing). Extract a shared helper that accepts a field set.

- [ ] **Step 1: Add slim\_listing to utils/\_\_init\_\_.py**

Read current `src/reverb_mcp/utils/__init__.py` first, then replace its full contents with:

```python
from __future__ import annotations

from typing import Any


def slim_listing(listing: dict[str, Any], fields: frozenset[str]) -> dict[str, Any]:
    """Return a listing dict containing only the specified fields."""
    return {k: v for k, v in listing.items() if k in fields}
```

- [ ] **Step 2: Update listings.py to use shared helper**

In `src/reverb_mcp/tools/listings.py`:

Add import (in the existing imports block, after `from reverb_mcp.utils.pagination import paginate_all`):

```python
from reverb_mcp.utils import slim_listing
```

Replace the `_LISTING_FIELDS` set and `_slim_listing` function:

```python
_LISTING_FIELDS: frozenset[str] = frozenset({
    "id", "title", "make", "model", "condition", "price",
    "inventory", "state", "created_at", "published_at", "slug", "sku",
})
```

In `find_my_listings`, replace `_slim_listing(listing)` with `slim_listing(listing, _LISTING_FIELDS)`.

- [ ] **Step 3: Update pricing.py to use shared helper**

In `src/reverb_mcp/tools/pricing.py`:

Add import (after `from reverb_mcp.utils.pagination import paginate_all`):

```python
from reverb_mcp.utils import slim_listing
```

Replace the `_LISTING_FIELDS` set and `_slim_listing` function:

```python
_LISTING_FIELDS: frozenset[str] = frozenset({
    "id", "title", "make", "model", "condition", "price",
    "inventory", "state", "created_at", "published_at", "slug",
})
```

In `search_listings`, replace `_slim_listing(listing)` with `slim_listing(listing, _LISTING_FIELDS)`.

- [ ] **Step 4: Run full test suite and checks**

```bash
uv run pytest -m "not integration" -q
uv run mypy src/ && uv run ruff check .
```

Expected: all pass, clean.

- [ ] **Step 5: Commit**

```bash
git add src/reverb_mcp/utils/__init__.py src/reverb_mcp/tools/listings.py src/reverb_mcp/tools/pricing.py
git commit -m "refactor: extract shared slim_listing helper to utils"
```

---

## Task 7: Add my\_listings\_response fixture

**Files:**

- Create: `tests/fixtures/my_listings.json`
- Modify: `tests/conftest.py`
- Modify: `tests/tools/test_listings.py`

`find_my_listings` tests construct inline responses instead of loading from a fixture file. This is inconsistent with the pattern used by all other tools.

- [ ] **Step 1: Create tests/fixtures/my\_listings.json**

```json
{
  "listings": [
    {
      "id": 11111,
      "title": "Roland Juno-106",
      "make": "Roland",
      "model": "Juno-106",
      "condition": {"display_name": "Excellent"},
      "price": {"amount": "1299.00", "currency": "USD"},
      "inventory": 1,
      "state": {"slug": "live"},
      "created_at": "2024-01-15T10:00:00Z",
      "published_at": "2024-01-15T10:05:00Z",
      "slug": "roland-juno-106",
      "sku": "JUNO-001"
    }
  ],
  "total": 1,
  "_links": {}
}
```

- [ ] **Step 2: Add fixture to conftest.py**

In `tests/conftest.py`, add after the existing fixtures:

```python
@pytest.fixture
def my_listings_response() -> dict[str, Any]:
    """Load tests/fixtures/my_listings.json."""
    return _load_fixture("my_listings.json")
```

- [ ] **Step 3: Update test\_listings.py to use fixture**

In `TestFindMyListings`, update `test_success`:

```python
def test_success(self, mock_client: MagicMock, my_listings_response: dict[str, Any]) -> None:
    mock_client.get.return_value = my_listings_response

    from reverb_mcp.tools.listings import find_my_listings

    result = find_my_listings(mock_client)
    assert result["success"] is True
    assert result["data"]["total"] == 1
    assert result["data"]["listings"][0]["id"] == 11111
```

Update `test_defaults_to_state_all`:

```python
def test_defaults_to_state_all(self, mock_client: MagicMock, my_listings_response: dict[str, Any]) -> None:
    mock_client.get.return_value = my_listings_response

    from reverb_mcp.tools.listings import find_my_listings

    find_my_listings(mock_client)
    params = mock_client.get.call_args[1].get("params", {})
    assert params.get("state") == "all"
```

Update cache tests:

```python
def test_second_call_uses_cache(self, mock_client: MagicMock, my_listings_response: dict[str, Any]) -> None:
    mock_client.get.return_value = my_listings_response

    from reverb_mcp.tools.listings import find_my_listings

    find_my_listings(mock_client)
    find_my_listings(mock_client)
    mock_client.get.assert_called_once()

def test_force_refresh_bypasses_cache(self, mock_client: MagicMock, my_listings_response: dict[str, Any]) -> None:
    mock_client.get.return_value = my_listings_response

    from reverb_mcp.tools.listings import find_my_listings

    find_my_listings(mock_client)
    find_my_listings(mock_client, force_refresh=True)
    assert mock_client.get.call_count == 2
```

- [ ] **Step 4: Run tests**

```bash
uv run pytest tests/tools/test_listings.py -v
```

Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add tests/fixtures/my_listings.json tests/conftest.py tests/tools/test_listings.py
git commit -m "test: add my_listings_response fixture for find_my_listings tests"
```

---

## Task 8: Implement send\_direct\_offer

**Files:**

- Modify: `src/reverb_mcp/tools/listings.py`
- Modify: `src/reverb_mcp/server.py`
- Modify: `tests/tools/test_listings.py`
- Modify: `tests/unit/test_server.py`

`send_direct_offer` is in the AGENTS.md spec but was never implemented. The tool sends a seller-initiated direct offer to a potential buyer. The endpoint URL is retrieved from the listing's HAL `_links.make_offer.href`.

Flow:

1. GET `/listings/{listing_id}` to retrieve the listing and its `_links`
2. Extract `_links.make_offer.href`
3. POST to that URL with `{"price": {"amount": price_amount, "currency": price_currency}}`
4. Optionally include `{"shipping_price": {"amount": shipping_amount, "currency": price_currency}}`

- [ ] **Step 1: Write failing tests**

Add `TestSendDirectOffer` class to `tests/tools/test_listings.py`:

```python
class TestSendDirectOffer:
    """Tests for send_direct_offer tool."""

    def test_success(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        offer_url = "https://api.reverb.com/api/my/offers/direct"
        listing_with_links = {**listing_response, "_links": {"make_offer": {"href": offer_url}}}
        mock_client.get.return_value = listing_with_links
        mock_client.post.return_value = {"id": 999, "status": "pending"}

        from reverb_mcp.tools.listings import send_direct_offer

        result = send_direct_offer(
            mock_client,
            listing_id=12345,
            price_amount="1200.00",
            price_currency="USD",
        )
        assert result["success"] is True
        mock_client.get.assert_called_once_with("/listings/12345")
        payload = mock_client.post.call_args[1]["json_body"]
        assert payload["price"] == {"amount": "1200.00", "currency": "USD"}

    def test_with_shipping(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        offer_url = "https://api.reverb.com/api/my/offers/direct"
        listing_with_links = {**listing_response, "_links": {"make_offer": {"href": offer_url}}}
        mock_client.get.return_value = listing_with_links
        mock_client.post.return_value = {"id": 999}

        from reverb_mcp.tools.listings import send_direct_offer

        result = send_direct_offer(
            mock_client,
            listing_id=12345,
            price_amount="1200.00",
            price_currency="USD",
            shipping_amount="15.00",
        )
        assert result["success"] is True
        payload = mock_client.post.call_args[1]["json_body"]
        assert payload["shipping_price"] == {"amount": "15.00", "currency": "USD"}

    def test_missing_listing_id(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import send_direct_offer

        result = send_direct_offer(mock_client, listing_id=0, price_amount="100.00", price_currency="USD")
        assert result["success"] is False
        assert "listing_id" in result["error"]["message"].lower()

    def test_missing_price(self, mock_client: MagicMock) -> None:
        from reverb_mcp.tools.listings import send_direct_offer

        result = send_direct_offer(mock_client, listing_id=12345, price_amount="", price_currency="USD")
        assert result["success"] is False
        assert "price_amount" in result["error"]["message"].lower()

    def test_no_make_offer_link(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        mock_client.get.return_value = {**listing_response, "_links": {}}

        from reverb_mcp.tools.listings import send_direct_offer

        result = send_direct_offer(mock_client, listing_id=12345, price_amount="100.00", price_currency="USD")
        assert result["success"] is False
        assert "make_offer" in result["error"]["message"].lower()

    def test_api_error_on_get(self, mock_client: MagicMock) -> None:
        from reverb_mcp.exceptions import ReverbMCPError
        from reverb_mcp.tools.listings import send_direct_offer

        mock_client.get.side_effect = ReverbMCPError("Error")
        result = send_direct_offer(mock_client, listing_id=12345, price_amount="100.00", price_currency="USD")
        assert result["success"] is False

    def test_api_error_on_post(self, mock_client: MagicMock, listing_response: dict[str, Any]) -> None:
        from reverb_mcp.exceptions import ReverbMCPError
        from reverb_mcp.tools.listings import send_direct_offer

        offer_url = "https://api.reverb.com/api/my/offers/direct"
        mock_client.get.return_value = {**listing_response, "_links": {"make_offer": {"href": offer_url}}}
        mock_client.post.side_effect = ReverbMCPError("Error")
        result = send_direct_offer(mock_client, listing_id=12345, price_amount="100.00", price_currency="USD")
        assert result["success"] is False
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
uv run pytest tests/tools/test_listings.py::TestSendDirectOffer -v
```

Expected: FAIL - `send_direct_offer` does not exist yet.

- [ ] **Step 3: Implement send\_direct\_offer in listings.py**

Add after `create_sale` in `src/reverb_mcp/tools/listings.py`:

```python
def send_direct_offer(
    client: ReverbClient,
    *,
    listing_id: int,
    price_amount: str,
    price_currency: str,
    shipping_amount: str | None = None,
) -> ToolResult:
    """Send a direct offer to a potential buyer for a listing.

    Fetches the listing to retrieve the make_offer HAL link, then POSTs
    the offer payload to that URL.
    """
    if not listing_id:
        return error_result("validation_error", "listing_id is required.")
    if not price_amount:
        return error_result("validation_error", "price_amount is required.")
    if not price_currency:
        return error_result("validation_error", "price_currency is required.")

    try:
        listing = client.get(f"/listings/{listing_id}")
    except ReverbMCPError as exc:
        logger.exception("send_direct_offer: failed to fetch listing")
        return error_result("api_error", str(exc))

    offer_href: str | None = listing.get("_links", {}).get("make_offer", {}).get("href")
    if not offer_href:
        return error_result(
            "validation_error",
            "Listing does not have a make_offer link. Direct offers may not be available for this listing.",
        )

    payload: dict[str, Any] = {
        "price": {"amount": price_amount, "currency": price_currency},
    }
    if shipping_amount is not None:
        payload["shipping_price"] = {"amount": shipping_amount, "currency": price_currency}

    try:
        response = client.post(offer_href, json_body=payload)
    except ReverbMCPError as exc:
        logger.exception("send_direct_offer: failed to submit offer")
        return error_result("api_error", str(exc))

    return success_result(response)
```

- [ ] **Step 4: Run tool tests to confirm they pass**

```bash
uv run pytest tests/tools/test_listings.py::TestSendDirectOffer -v
```

Expected: all pass.

- [ ] **Step 5: Add server handler for send\_direct\_offer in server.py**

Add after the `create_sale` handler in `src/reverb_mcp/server.py`:

```python
@mcp.tool()
def send_direct_offer(
    listing_id: int,
    price_amount: str,
    price_currency: str,
    *,
    shipping_amount: str | None = None,
) -> str:
    """Send a seller-initiated direct offer to a potential buyer."""
    return json.dumps(
        listings.send_direct_offer(
            _get_client(),
            listing_id=listing_id,
            price_amount=price_amount,
            price_currency=price_currency,
            shipping_amount=shipping_amount,
        )
    )
```

- [ ] **Step 6: Update tool count in test\_server.py**

In `test_has_expected_tool_count`, update the count from 38 to 39 and fix the comment:

```python
def test_has_expected_tool_count(self) -> None:
    from reverb_mcp.server import mcp

    tools = mcp._tool_manager.list_tools()
    # 4 reference + 3 pricing + 12 listings + 5 orders
    # + 2 negotiations + 10 shop + 3 payments = 39
    assert len(tools) == 39
```

Also add a server handler call-through test:

```python
def test_send_direct_offer_calls_through(self) -> None:
    mock_result = {"success": True, "data": {"id": 999}, "error": None}
    with (
        patch("reverb_mcp.server._get_client", return_value=MagicMock()),
        patch("reverb_mcp.server.listings.send_direct_offer", return_value=mock_result) as mock_fn,
    ):
        result = server_module.send_direct_offer(
            listing_id=12345,
            price_amount="1200.00",
            price_currency="USD",
        )
        assert json.loads(result)["success"] is True
        mock_fn.assert_called_once()
```

- [ ] **Step 7: Run full test suite and checks**

```bash
uv run pytest -m "not integration" -q
uv run mypy src/ && uv run ruff check .
```

Expected: all pass, clean.

- [ ] **Step 8: Commit**

```bash
git add src/reverb_mcp/tools/listings.py src/reverb_mcp/server.py tests/tools/test_listings.py tests/unit/test_server.py
git commit -m "feat: implement send_direct_offer tool"
```

---

## Final Verification

- [ ] **Run all checks**

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src/ && uv run pytest -m "not integration"
```

Expected: clean lint, clean types, all tests pass, coverage >= 80%.

- [ ] **Update AGENTS.md**

In the `tools/listings.py` table, confirm `send_direct_offer` row is present with correct params. In the `config.py` section, confirm `RATE_LIMIT_RPS` and `CACHE_TTL_HOURS` are absent.
