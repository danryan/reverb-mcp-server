# Arbitrage Capability -- Design Spec

**Date:** 2026-04-03
**Status:** Approved

## Overview

Two MCP prompts that give Claude the workflow to find underpriced gear on Reverb and flag the user's own listings priced below market. No new tools or API calls -- all data comes from existing tools: `search_listings`, `search_sold_listings`, `get_price_guide`, and `find_my_listings`.

The skill file (`skill/reverb-reseller/SKILL.md`) gets a new "Arbitrage & Deal Finding" section and a new reference doc (`references/arbitrage.md`).

## Prompts

### `find_arbitrage_deals`

**Location:** `src/reverb_mcp/prompts/templates.py`

**Arguments:**

| Name | Type | Required | Default | Notes |
|---|---|---|---|---|
| `query` | string | no* | -- | Search query (e.g. "Roland JX-08"). Required if `category_uuid` not provided. |
| `category_uuid` | string | no* | none | Browse a category feed instead of keyword search. Required if `query` not provided. If the user provides a category name rather than a UUID, call `get_categories` first to resolve it. |
| `max_price` | string (USD) | no | none | Upper bound on active listing price |
| `condition` | string | no | none | Filter active listings and sold comps to a specific condition (e.g. "Excellent") |
| `min_discount_pct` | int | no | 15 | Minimum % below median sold to include in results |

*At least one of `query` or `category_uuid` must be provided. If neither is given, return an error.

**Two operating modes:**

**Keyword mode** (`query` provided, `category_uuid` optional):

1. Call `search_listings(query, state=live, price_max=max_price, condition=condition, category_uuid=category_uuid)` for active listings.
2. Call `search_sold_listings(query, condition=condition)` once for all comps.
3. Call `get_price_guide(query)` for the estimated range.
4. Compute median of the last 10 sold prices. If fewer than 5 sold comps exist, note the thin market and proceed with a warning.
5. For each active listing compute `discount_pct = (median - list_price) / median * 100`.
6. Filter to listings where `discount_pct >= min_discount_pct`.
7. For each candidate compute `estimated_profit = median * 0.923 - list_price` (resold at median after ~7.7% Reverb fees). Conservative estimate -- assumes full asking price purchase.
8. Rank by `estimated_profit` descending.
9. Present a table: title, condition, list price, median sold, discount %, estimated profit, Reverb URL.
10. If no listings pass the filter, report "No deals found for [query] at [min_discount_pct]% discount threshold" and suggest lowering the threshold or broadening the condition filter.

**Category browse mode** (`category_uuid` provided, no `query`):

1. If the user provided a category name, call `get_categories` to resolve the UUID first.
2. Call `search_listings(category_uuid=category_uuid, state=live, sort=date, price_max=max_price, condition=condition)` to get newest listings in the category.
3. For each listing, build a per-item sold comps query: `make + " " + model` if both fields are present, fall back to `title`.
4. Call `search_sold_listings(per_item_query, condition=condition)` per unique make+model. Results are cached -- repeated calls for the same query are free after the first run.
5. Compute per-item median from the last 10 sold prices. Skip items with fewer than 5 sold comps (note as "thin market -- skipped").
6. Compute `discount_pct = (median - list_price) / median * 100` for each item.
7. Filter to listings where `discount_pct >= min_discount_pct`.
8. Compute `estimated_profit = median * 0.923 - list_price` per candidate.
9. Rank by `estimated_profit` descending.
10. Present a table: title, condition, list price, median sold, discount %, estimated profit, Reverb URL, listed date.
11. If no listings pass the filter, report "No deals found in [category] at [min_discount_pct]% discount threshold" and suggest lowering the threshold or broadening the condition filter.

**Caveats to surface:**

- Profit estimate assumes purchase at full asking price -- actual profit is higher if negotiated down.
- If `condition` is not specified, sold comps may mix conditions and skew the median.
- High-shipping-weight items (large cabs, pianos) have lower effective profit after freight.
- Thin sold history (< 5 comps) means the median is unreliable -- those items are skipped.
- Category browse mode makes one `search_sold_listings` API call per unique make+model on first run; subsequent runs for the same models are served from cache.

---

### `scan_my_listings_for_underpricing`

**Location:** `src/reverb_mcp/prompts/templates.py`

**Arguments:**

| Name | Type | Required | Default | Notes |
|---|---|---|---|---|
| `category` | string | no | none | Filter by category name (case-insensitive) to scope the scan |
| `min_gap_pct` | int | no | 10 | Flag listings priced more than this % below median sold |

**Workflow:**

1. Call `find_my_listings(state=live)` to get all active listings.
2. If `category` provided, filter results by category name (case-insensitive).
3. For each listing: build the sold comps query using `make + " " + model` if both fields are present; fall back to `title` if either is blank.
4. Call `search_sold_listings(query)` for each listing. Results are cached -- repeated calls for the same make+model hit the cache; first run across many unique models will make one API call per unique model.
5. Compute median sold price from results. Skip the listing if fewer than 3 sold comps exist (note as "insufficient data").
6. Flag listings where `list_price < median * (1 - min_gap_pct / 100)`.
7. For each flagged listing compute the gap and suggested price (`median * 0.95`).
8. Include days-on-market (today minus `published_at`) in the output.
9. Present a table: title, current price, median sold, gap amount, suggested price, days on market.
10. After the table, note: listings flagged that have been live > 30 days may have a demand problem rather than a pricing problem -- consider condition, description quality, and photos before repricing.

**Caveats to surface:**

- Condition differences can skew the median -- if your listing is in worse condition than typical sold comps, the suggested price may be too high.
- First run with many listings makes one `search_sold_listings` API call per unique make+model. Subsequent runs are served from cache.
- Use `category` to scope the scan if you have many listings, to reduce first-run API call volume.

---

## Skill Updates

### `skill/reverb-reseller/SKILL.md`

Add a new **Section 8: Arbitrage & Deal Finding** covering:

- When to use `find_arbitrage_deals` vs `scan_my_listings_for_underpricing`
- How to interpret results (profit estimates are pre-shipping-label; adjust for heavy items)
- Tip: always pass `condition` to `find_arbitrage_deals` for apples-to-apples comps
- Thin market warning (< 5 sold comps = proceed with caution)
- Demand vs pricing problem distinction (listings live > 30 days at market price)

### `skill/reverb-reseller/references/arbitrage.md`

New reference file covering:

- Fee math for buy-resell: `estimated_profit = median_sold * 0.923 - purchase_price`
- Why the estimate is conservative: assumes full ask; negotiating purchase price improves margin
- Condition adjustment multipliers (from `pricing_strategy.md`): Mint ~1.15x, Good ~0.85x
- How to handle thin markets (< 5 comps: widen query, remove condition filter, check price guide)
- When to skip a deal: < 5 sold comps with no fallback, condition mismatch unresolvable, high-freight items, < $20 estimated profit
- Caching behavior: `search_sold_listings` is cached per query; first-run cost is one call per unique make+model
- Seasonal timing notes (Nov-Dec peak affects both buy and sell prices)

## Out of Scope

- Auto-purchasing (no Reverb buy API)
- Cross-market comparison (eBay, Guitar Center, etc.)
- Auto-repricing flagged listings (flagging only -- user decides)
- Alerting / scheduled scans
