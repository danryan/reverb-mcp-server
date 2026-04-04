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

`find_deals` automatically falls back when no price guide median is available for a make+model. Instead of skipping those listings, it returns the cheapest active listing for that model with `no_comps: true` and null market fields.

When you see `no_comps: true` entries:

- No sold history to compare against - the price shown is simply the lowest asking price currently listed.
- You can still act on them: cross-reference manually with `search_sold_listings` or `get_price_guide` to get more context.
- If you want only arbitrage-qualified results, filter to `no_comps: false` entries.

If you need better comps for a thin-market item:

1. Widen the query (drop model variant, search make only).
2. Remove condition filter and apply a multiplier from the table below.
3. Call `get_price_guide` directly with a broader query.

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
