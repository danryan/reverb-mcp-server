# Caching for Search and Paginated Tools — Design Spec

**Date:** 2026-04-03
**Status:** Approved

## Overview

Extend the existing `TTLCache` infrastructure to cover search and paginated tools that return large payloads. Reference tools (`get_categories`, `get_listing_conditions`, `get_shipping_regions`, `get_currencies`) are already cached at 24h. This adds caching for pricing and listing tools with a shorter, configurable TTL (default 15 minutes).

## Approach

Hybrid of module-level cache instances (existing pattern) and a decorator factory (new). A `make_cached(cache, ttl_seconds)` function in `utils/cache.py` returns a decorator. Each tool module that needs caching owns a module-level `TTLCache` instance and binds a `_cached` decorator from it. Functions are decorated with `@_cached`.

No write-through invalidation. Stale data within the TTL window is acceptable.

## Cache Key Strategy

Keys are derived from `fn.__name__` + JSON-serialized non-client args. The leading `ReverbClient` arg is excluded by `isinstance` check. Example: `search_sold_listings:{"query": "moog matriarch", "condition": "excellent"}`.

A `_make_key(fn_name, args, kwargs)` helper in `utils/cache.py` handles serialization.

## Configuration

Add `SEARCH_CACHE_TTL_MINUTES` to `config.py` alongside the existing `CACHE_TTL_HOURS`:

```python
SEARCH_CACHE_TTL_MINUTES: int = int(os.getenv("SEARCH_CACHE_TTL_MINUTES", "15"))
```

## Tools to Cache

| Tool | Module | TTL |
|---|---|---|
| `search_sold_listings` | tools/pricing.py | 15 min (configurable) |
| `search_listings` | tools/pricing.py | 15 min (configurable) |
| `get_price_guide` | tools/pricing.py | 15 min (configurable) |
| `find_my_listings` | tools/listings.py | 15 min (configurable) |

Reference tools remain at 24h — no changes to `tools/reference.py`.

## Files

| File | Change |
|---|---|
| `src/reverb_mcp/utils/cache.py` | Add `_make_key()` and `make_cached()` |
| `src/reverb_mcp/config.py` | Add `SEARCH_CACHE_TTL_MINUTES` |
| `src/reverb_mcp/tools/pricing.py` | Add `_cache`, `_cached`, decorate 3 functions |
| `src/reverb_mcp/tools/listings.py` | Add `_cache`, `_cached`, decorate `find_my_listings` |
| `tests/utils/test_cache.py` | Tests for `make_cached` and `_make_key` |

## Out of Scope

- Cache invalidation on writes (mutations like `update_listing` do not clear the cache)
- Caching `get_listing` (single-item fetches — small payload, not requested)
- Persistent cache (disk/Redis) — in-memory only, resets on server restart
- Per-tool TTL configuration — one env var covers all search/pricing tools
