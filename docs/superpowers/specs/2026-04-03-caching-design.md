# Caching for Search and Paginated Tools — Design Spec

**Date:** 2026-04-03
**Status:** Approved

## Overview

Extend the existing `TTLCache` infrastructure to cover search and paginated tools that return large payloads. Reference tools (`get_categories`, `get_listing_conditions`, `get_shipping_regions`, `get_currencies`) are already cached at 24h. This adds caching for pricing and listing tools with a shorter, configurable TTL (default 15 minutes), and wires up `paginate_all` so full result sets are fetched and cached in one call.

## Approach

Hybrid of module-level cache instances (existing pattern) and a decorator factory (new). A `make_cached(cache, ttl_seconds)` function in `utils/cache.py` returns a decorator. Each tool module that needs caching owns a module-level `TTLCache` instance and binds a `_cached` decorator from it. Functions are decorated with `@_cached`.

No write-through invalidation. Stale data within the TTL window is acceptable.

## Pagination

`find_my_listings`, `search_listings`, and `search_sold_listings` currently do single-page fetches. They will be updated to use `paginate_all` internally so the full result set is returned and cached as one entry.

- `page` param is removed from these three functions — it is meaningless when all pages are fetched automatically.
- `find_my_listings` gains a `force_refresh: bool = False` parameter. When `True`, the cache entry is invalidated before fetching, guaranteeing a fresh result. Use this after mutations (publish, end, delete) when the caller knows their inventory just changed.
- `per_page` is kept as an efficiency knob controlling API round-trip size (default bumped from 10 to 50). It does not affect total results returned.
- `paginate_all` gains an optional `max_items: int | None = None` parameter. When set, accumulation stops once that many items have been collected. Used by search tools to cap result size. `find_my_listings` passes `None` (no cap — fetch everything).
- `get_price_guide` has no pagination; it is cached as a single result.

## Cache Key Strategy

Keys are derived from `fn.__name__` + JSON-serialized non-client args, with `per_page` excluded (same data regardless of page size). The leading `ReverbClient` arg is excluded by `isinstance` check.

Example: `search_sold_listings:{"query": "moog matriarch", "condition": "excellent"}`

A `_make_key(fn_name, args, kwargs, exclude_keys)` helper in `utils/cache.py` handles serialization. `exclude_keys` defaults to `{"per_page"}`.

## Configuration

Add to `config.py` alongside the existing `CACHE_TTL_HOURS`:

```python
SEARCH_CACHE_TTL_MINUTES: int = int(os.getenv("SEARCH_CACHE_TTL_MINUTES", "15"))
MY_LISTINGS_CACHE_TTL_MINUTES: int = int(os.getenv("MY_LISTINGS_CACHE_TTL_MINUTES", "2"))
SEARCH_MAX_RESULTS: int = int(os.getenv("SEARCH_MAX_RESULTS", "100"))
```

`SEARCH_MAX_RESULTS` caps total items returned by search tools (`search_listings`, `search_sold_listings`). `find_my_listings` has no cap.

`MY_LISTINGS_CACHE_TTL_MINUTES` is kept short (default 2 min) because the seller's own inventory changes frequently.

## Tools to Cache

| Tool | Module | TTL | Max results |
|---|---|---|---|
| `search_listings` | tools/pricing.py | 15 min | `SEARCH_MAX_RESULTS` (default 100) |
| `search_sold_listings` | tools/pricing.py | 15 min | `SEARCH_MAX_RESULTS` (default 100) |
| `get_price_guide` | tools/pricing.py | 15 min | n/a (no pagination) |
| `find_my_listings` | tools/listings.py | 2 min (separate config) | none (fetch all) |

Reference tools remain at 24h — no changes to `tools/reference.py`.

## Files

| File | Change |
|---|---|
| `src/reverb_mcp/utils/cache.py` | Add `_make_key()` and `make_cached()` |
| `src/reverb_mcp/utils/pagination.py` | Add `max_items` parameter to `paginate_all` |
| `src/reverb_mcp/config.py` | Add `SEARCH_CACHE_TTL_MINUTES`, `MY_LISTINGS_CACHE_TTL_MINUTES`, `SEARCH_MAX_RESULTS` |
| `src/reverb_mcp/tools/pricing.py` | Use `paginate_all`, remove `page` param, add `_cache`/`_cached`, decorate 3 functions |
| `src/reverb_mcp/tools/listings.py` | Use `paginate_all`, remove `page` param, add `force_refresh` param, add `_cache`/`_cached`, decorate `find_my_listings` |
| `tests/utils/test_cache.py` | Tests for `make_cached` and `_make_key` |
| `tests/utils/test_pagination.py` | Tests for `max_items` behaviour |

## Out of Scope

- Cache invalidation on writes (mutations like `update_listing` do not clear the cache)
- Caching `get_listing` (single-item fetches — small payload, not requested)
- Persistent cache (disk/Redis) — in-memory only, resets on server restart
- Per-tool TTL configuration — one env var covers all search/pricing tools
- Migrating reference tools to `make_cached` decorator (they work correctly today)
