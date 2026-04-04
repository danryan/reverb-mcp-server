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

| Name | Type | Required | Default |
|---|---|---|---|
| `query` | string | yes | -- |
| `max_price` | string (USD) | no | none |
| `min_discount_pct` | int | no | 15 |

**Workflow:**

1. Call `search_listings(query, state=live, price_max=max_price)` for active listings.
2. Call `search_sold_listings(query)` for recent sold prices.
3. Call `get_price_guide(query)` for the estimated range.
4. Compute median of the last 10 sold prices. If fewer than 5 sold comps exist, note the thin market and proceed with a warning.
5. For each active listing compute `discount_pct = (median - list_price) / median * 100`.
6. Filter to listings where `discount_pct >= min_discount_pct`.
7. For each candidate compute `estimated_profit = median * 0.923 - list_price` (resold at median after ~7.7% fees).
8. Rank by `estimated_profit` descending.
9. Present a table: title, list price, median sold, discount %, estimated profit, Reverb URL.

**Caveats to surface:**

- Condition differences between the active listing and sold comps affect reliability.
- High-shipping-weight items (large cabs, pianos) have lower effective profit after freight.
- Thin sold history (< 5 comps) means the median is unreliable -- flag explicitly.

---

### `scan_my_listings_for_underpricing`

**Location:** `src/reverb_mcp/prompts/templates.py`

**Arguments:**

| Name | Type | Required | Default |
|---|---|---|---|
| `category` | string | no | none |

**Workflow:**

1. Call `find_my_listings(state=live)` to get all active listings.
2. If `category` provided, filter results by category name (case-insensitive).
3. For each listing call `search_sold_listings(query=make + " " + model)`.
4. Compute median sold price from results.
5. Flag listings where `list_price < median * 0.90` (more than 10% below market).
6. For each flagged listing compute the gap and suggested price (`median * 0.95`).
7. Present a table: title, current price, median sold, gap amount, suggested price.

**Caveats to surface:**

- Condition differences can make median comparisons misleading -- note if the listing condition differs significantly from typical sold comps.
- If a listing has been live > 30 days and is already at market, that signals a demand problem, not a pricing problem.

---

## Skill Updates

### `skill/reverb-reseller/SKILL.md`

Add a new **Section 8: Arbitrage & Deal Finding** covering:

- When to use `find_arbitrage_deals` vs `scan_my_listings_for_underpricing`
- How to interpret results (profit estimates are pre-shipping-label; adjust for heavy items)
- Thin market warning (< 5 sold comps = proceed with caution)
- Condition mismatch warning (compare like for like where possible)

### `skill/reverb-reseller/references/arbitrage.md`

New reference file covering:

- Fee math for buy-resell: `estimated_profit = median_sold * 0.923 - purchase_price`
- Condition adjustment multipliers (from `pricing_strategy.md`): Mint ~1.15x, Good ~0.85x
- How to handle thin markets
- When to skip a deal: < 5 sold comps, condition mismatch, high-freight items, < $20 estimated profit
- Seasonal timing notes (Nov-Dec peak affects both buy and sell prices)

## Out of Scope

- Auto-purchasing (no Reverb buy API)
- Cross-market comparison (eBay, Guitar Center, etc.)
- Auto-repricing flagged listings (flagging only -- user decides)
- Alerting / scheduled scans
