# Pricing Strategy Reference

## Median vs Mean

Always use **median** sold price, not mean. Reverb sold data frequently has outliers (rare variants, bundle deals, damaged items sold cheap). Median is robust against these.

Filter outliers: discard the top and bottom 10% of sold prices before computing statistics.

## Condition Multipliers

Approximate adjustment from median sold price:

| Condition | Multiplier |
|---|---|
| Mint | ~1.15x |
| Excellent | ~1.05x (baseline) |
| Very Good | ~0.95x |
| Good | ~0.85x |
| Fair | ~0.70x |
| Poor | ~0.50x |

These are rough guides. Actual premiums depend on the item category and how condition-sensitive buyers are for that gear type.

## Seasonal Timing

- **November-December:** Peak demand. Holiday buying. Price at the higher end.
- **January (post-NAMM):** Dip in used prices as new gear announcements cause sellers to offload. Avoid listing vintage/high-value items here unless urgent.
- **Spring (March-May):** Steady demand. Good baseline period.
- **Summer:** Slight dip. Many buyers on vacation.
- **September-October:** Uptick as fall buying season starts.

## Discontinued vs Current Models

- **Discontinued gear:** Commands a premium if it has a cult following (vintage synths, boutique pedals). Price at upper quartile of sold comps.
- **Gear with a successor model:** The older model depreciates when the new one launches. Price at lower quartile and consider listing quickly after announcement.
- **Limited editions / special runs:** Significant premiums. Compare only against the same variant, not the standard model.

## Fee Math

Reverb's fee structure (as of 2024):

```
net = sale_price - (sale_price × 0.05) - (total × 0.027) - shipping_label_fee

Where:
  sale_price = item price (not including shipping)
  total = sale_price + shipping charged to buyer
  selling_fee = sale_price × 5%
  payment_processing = total × 2.7%
  shipping_label_fee = cost if you buy a label through Reverb (varies)
```

Example: $1,000 item + $25 shipping
- Selling fee: $50.00
- Payment processing: $27.68
- Net (before shipping label): $947.33

Always present the net payout so the seller understands their actual take-home.

## Free Shipping Strategy

Baking shipping into the price and offering "free shipping" improves conversion rates on Reverb. Buyers filter by "free shipping" and listings appear more competitive.

Tradeoff: the selling fee (5%) applies to the full price including baked-in shipping, so you pay slightly more in fees. For most items, the conversion benefit outweighs this.

## Bumps vs Price Drops vs Sales

- **Bump:** Pushes listing to the top of search. Good for items in competitive categories. Use when the listing is fairly priced but buried.
- **Price drop:** Notifies watchers. Effective if you have watchers but no bites. Drop 5-10%.
- **Sale:** Creates urgency with a visible crossed-out price. Use for items listed >30 days.

Best sequence: list at market + 10% → wait 2 weeks → bump → wait 1 week → price drop 5% → wait 2 weeks → create sale 10%.
