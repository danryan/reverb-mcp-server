# Arbitrage & Deal Finding

## Fee Math for Buy-Resell

Formula: `estimated_profit = median_sold * 0.923 - purchase_price` where 0.923 = 1 - 0.077 (5% selling fee + 2.7% payment processing). Conservative: assumes full asking price purchase and resale at median. Example: median sold = $500, listing price = $350, estimated_profit = 500 * 0.923 - 350 = $111.50.

## Condition Adjustment Multipliers

| Condition | Multiplier |
|---|---|
| Mint | ~1.15x |
| Excellent | ~1.05x |
| Very Good | ~0.95x |
| Good | ~0.85x |
| Fair | ~0.70x |
| Poor | ~0.50x |

Note: apply to mixed-condition medians to estimate value at a specific condition tier.

## Handling Thin Markets

A thin market has fewer than 5 sold comps -- the median is unreliable. Steps:

1. Widen the query.
2. Remove condition filter and apply a multiplier.
3. Call `get_price_guide`.
4. Skip if still thin.

## When to Skip a Deal

- Fewer than 5 comps with wide price guide range (>50% spread)
- Unresolvable condition mismatch
- Heavy item where freight exceeds estimated profit
- Estimated profit under $20
- Listing live 60+ days

## Caching

`search_sold_listings` results are cached per query for `SEARCH_CACHE_TTL_MINUTES` (default 15 minutes). `scan_my_listings_for_underpricing` makes one API call per unique make+model on first run; subsequent runs within the cache window are free. Use `category=` to reduce first-run API call volume.

## Seasonal Timing

- Nov-Dec peak demand (buy prices higher, margins tighten)
- Jan post-NAMM dip in used prices (good buying window)
- Summer slight demand dip (good time to buy, harder to resell quickly)
- Sep-Oct fall uptick (good time to list)
