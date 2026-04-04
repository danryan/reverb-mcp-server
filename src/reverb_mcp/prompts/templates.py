from __future__ import annotations

from mcp.types import GetPromptResult, Prompt, PromptArgument, PromptMessage, TextContent


def list_all_prompts() -> list[Prompt]:
    """Return all registered MCP prompts."""
    return [
        Prompt(
            name="price_my_item",
            description="Research market value for a specific item and recommend a list price.",
            arguments=[
                PromptArgument(name="make", description="Brand/manufacturer", required=True),
                PromptArgument(name="model", description="Model name", required=True),
                PromptArgument(
                    name="condition",
                    description="Item condition (e.g. Excellent, Good)",
                    required=False,
                ),
            ],
        ),
        Prompt(
            name="create_optimized_listing",
            description="Create a keyword-optimized Reverb listing as a draft.",
            arguments=[
                PromptArgument(name="make", description="Brand/manufacturer", required=True),
                PromptArgument(name="model", description="Model name", required=True),
                PromptArgument(name="condition", description="Item condition", required=True),
                PromptArgument(name="price", description="Listing price in USD", required=True),
            ],
        ),
        Prompt(
            name="daily_seller_dashboard",
            description=("Summarize all action items: orders to ship, offers to respond to, unread messages."),
        ),
        Prompt(
            name="competitive_analysis",
            description=("Analyze active and sold listings to produce a market positioning recommendation."),
            arguments=[
                PromptArgument(name="make", description="Brand/manufacturer", required=True),
                PromptArgument(name="model", description="Model name", required=True),
            ],
        ),
        Prompt(
            name="find_arbitrage_deals",
            description=(
                "Find underpriced listings on Reverb by comparing active prices to recent sold medians. "
                "Provide query (keyword search) or category_uuid (browse newest in a category) or both."
            ),
            arguments=[
                PromptArgument(
                    name="query",
                    description='Search query (e.g. "Roland JX-08"). Required if category_uuid not provided.',
                    required=False,
                ),
                PromptArgument(
                    name="category_uuid",
                    description=(
                        "Category UUID or name to browse newest listings. "
                        "Required if query not provided. Accepts a name -- will resolve to UUID via get_categories."
                    ),
                    required=False,
                ),
                PromptArgument(name="max_price", description="Upper price bound in USD", required=False),
                PromptArgument(
                    name="condition",
                    description='Filter active listings and sold comps to a condition (e.g. "Excellent")',
                    required=False,
                ),
                PromptArgument(
                    name="min_discount_pct",
                    description="Minimum % below median sold to include in results (default: 15)",
                    required=False,
                ),
            ],
        ),
        Prompt(
            name="scan_my_listings_for_underpricing",
            description=(
                "Scan your active listings and flag any priced below the current market median, "
                "with a suggested reprice."
            ),
            arguments=[
                PromptArgument(
                    name="category",
                    description="Filter scan to a category by name (case-insensitive)",
                    required=False,
                ),
                PromptArgument(
                    name="min_gap_pct",
                    description="Flag listings priced more than this % below median sold (default: 10)",
                    required=False,
                ),
            ],
        ),
    ]


def get_prompt_body(name: str, arguments: dict[str, str] | None = None) -> str:
    """Return the prompt text as a plain string. Used by FastMCP prompt handlers."""
    args = arguments or {}
    match name:
        case "price_my_item":
            return _price_my_item_body(args)
        case "create_optimized_listing":
            return _create_optimized_listing_body(args)
        case "daily_seller_dashboard":
            return _daily_seller_dashboard_body()
        case "competitive_analysis":
            return _competitive_analysis_body(args)
        case "find_arbitrage_deals":
            return _find_arbitrage_deals_body(args)
        case "scan_my_listings_for_underpricing":
            return _scan_my_listings_for_underpricing_body(args)
        case _:
            msg = f"Unknown prompt: {name}"
            raise ValueError(msg)


def get_prompt(name: str, arguments: dict[str, str] | None = None) -> GetPromptResult:
    """Build prompt messages for a given prompt name. Wraps get_prompt_body in MCP types."""
    body = get_prompt_body(name, arguments)
    return GetPromptResult(
        messages=[PromptMessage(role="user", content=TextContent(type="text", text=body))],
    )


def _price_my_item_body(args: dict[str, str]) -> str:
    make = args.get("make", "")
    model = args.get("model", "")
    condition = args.get("condition", "any condition")

    return f"""Research the market value of a {make} {model} in {condition} condition.

Follow these steps:
1. Call `search_sold_listings` with query "{make} {model}" to get recent sold prices.
2. Call `get_price_guide` with query "{make} {model}" for the estimated value range.
3. Call `search_listings` with query "{make} {model}" and state="live" to count current competition.
4. Compute the median of the last 10 sold prices. Count how many competing listings exist.
5. Recommend a list price 5-10% above the median sold price to leave room for offers.
6. Account for Reverb's ~7.7% total fees (5% selling fee + 2.7% payment processing) and present the estimated net payout.
7. Adjust upward for discontinued/rare items (use upper quartile) or downward if a successor model exists (lower quartile).

Present findings as: median sold price, price range, number of competitors, recommended list price, and estimated net after fees."""


def _create_optimized_listing_body(args: dict[str, str]) -> str:
    make = args.get("make", "")
    model = args.get("model", "")
    condition = args.get("condition", "")
    price = args.get("price", "")

    return f"""Create an optimized Reverb listing for a {make} {model} in {condition} condition, priced at ${price}.

Follow these steps:
1. Call `get_categories` to find the correct category UUID for this item.
2. Call `get_listing_conditions` to find the UUID for "{condition}" condition.
3. Build a keyword-rich title following the formula: Brand + Model + Variant + Color/Finish + Year (max ~80 chars).
4. Draft a structured description with sections: What It Is / Condition Details / What's Included / Shipping Info.
5. Call `create_listing` with make="{make}", model="{model}", the resolved condition UUID, category UUID, price amount="{price}", price currency="USD", and the optimized title and description. Set offers_enabled=true.
6. Create the listing as a DRAFT — do NOT publish yet.
7. Present the draft listing details and ask the user to confirm before publishing."""


def _daily_seller_dashboard_body() -> str:
    return """Compile my daily Reverb seller dashboard.

Follow these steps:
1. Call `get_orders_awaiting_shipment` to find orders that need shipping.
2. Call `get_negotiations` to find pending offers.
3. Call `get_messages` with unread_only=true to find unread buyer messages.
4. Summarize action items:
   - Orders to ship: list each with item name and buyer. Flag any past the 1-business-day SLA.
   - Offers to respond to: list each with item name, offer amount, and listing price.
   - Unread messages: list each with buyer name and time waiting. Flag any over 4 hours old.
5. Present as a concise dashboard with counts and prioritized action items."""


def _competitive_analysis_body(args: dict[str, str]) -> str:
    make = args.get("make", "")
    model = args.get("model", "")

    return f"""Perform a competitive analysis for {make} {model} on Reverb.

Follow these steps:
1. Call `search_listings` with query "{make} {model}" and state="live" to get active listings.
2. Call `search_sold_listings` with query "{make} {model}" to get recent sold data.
3. Compute: price distribution (min, median, max, quartiles) for both active and sold.
4. Count the number of active competing listings.
5. Note the average days-on-market from sold listings if available.
6. Produce a positioning recommendation:
   - If few competitors and strong sold prices: price at upper quartile.
   - If many competitors: price at or just below median to sell faster.
   - If stale market (long days-on-market): consider pricing aggressively or using bumps/sales.
7. Present as a market report with data tables and a clear pricing recommendation."""


def _find_arbitrage_deals_body(args: dict[str, str]) -> str:
    """Return the find_arbitrage_deals prompt body as a plain string."""
    query = args.get("query", "")
    category_uuid = args.get("category_uuid", "")
    max_price = args.get("max_price", "")
    condition = args.get("condition", "")
    min_discount_pct = args.get("min_discount_pct", "15")

    if not query and not category_uuid:
        return (
            "Error: at least one of query or category_uuid must be provided. "
            "Example: query='Roland JX-08' or category_uuid='<uuid or category name>'."
        )

    filter_parts = []
    if condition:
        filter_parts.append(f'condition="{condition}"')
    if max_price:
        filter_parts.append(f"price_max={max_price}")
    filter_str = (", " + ", ".join(filter_parts)) if filter_parts else ""
    sold_cond = f', condition="{condition}"' if condition else ""
    condition_tip = (
        "Condition filter active -- sold comps are condition-matched."
        if condition
        else "No condition filter -- comps may mix conditions. Pass condition= for more reliable results."
    )

    shared_steps = f"""
Deal analysis (apply after fetching listings and computing per-item or shared median):
- For each listing compute: discount_pct = (median - list_price) / median * 100
- Keep listings where discount_pct >= {min_discount_pct}.
- For each kept listing compute: estimated_profit = median * 0.923 - list_price
  (Conservative: assumes full asking price purchase and resale at median after ~7.7% Reverb fees.
  Negotiating the purchase price down increases actual profit.)
- Sort by estimated_profit descending.
- If no listings pass the filter, report: "No deals found at {min_discount_pct}% discount threshold."
  Suggest lowering min_discount_pct or removing the condition filter.

Notes:
- {condition_tip}
- Flag any listing that appears heavy (large cabs, pianos, studio monitors) -- freight reduces effective profit."""

    if not category_uuid:
        return f"""Find arbitrage deals for "{query}"{filter_str}.

Fetch steps:
1. Call `search_listings` with query="{query}", state="live"{filter_str}.
2. Call `search_sold_listings` with query="{query}"{sold_cond}.
3. Call `get_price_guide` with query="{query}" for the estimated value range.
4. Compute median of the last 10 sold prices. If fewer than 5 sold comps exist, warn that the market is thin and proceed with caution.

{shared_steps}

Output table columns: Title | Condition | List Price | Median Sold | Discount % | Est. Profit | URL
Build URLs as: https://reverb.com/item/{{slug}}"""

    query_note = f' Also pass query="{query}" to narrow within the category.' if query else ""
    return f"""Find arbitrage deals by scanning the newest listings in category "{category_uuid}"{filter_str}.

Fetch steps:
1. If "{category_uuid}" looks like a name rather than a UUID (UUIDs are 36 chars with hyphens), call `get_categories` and match by name (case-insensitive) to get the UUID.
2. Call `search_listings` with category_uuid=<resolved UUID>, state="live", sort="date"{filter_str}.{query_note}
3. For each listing, build the sold comps query: use make + " " + model if both are non-blank; fall back to title.
4. For each unique comps query, call `search_sold_listings` with that query{sold_cond}. Results are cached -- only unique make+model combinations hit the API.
   Compute per-listing median from the last 10 sold prices. Skip listings with fewer than 5 comps (note as "thin market -- skipped").

{shared_steps}

Output table columns: Title | Condition | List Price | Median Sold | Discount % | Est. Profit | Listed | URL
Build URLs as: https://reverb.com/item/{{slug}}
Listed = the listed_at or published_at field from the listing."""


def _scan_my_listings_for_underpricing_body(args: dict[str, str]) -> str:
    """Return the scan_my_listings_for_underpricing prompt body as a plain string."""
    category = args.get("category", "")
    min_gap_pct = args.get("min_gap_pct", "10")

    category_note = (
        f' Filter the results to listings whose category name matches "{category}" (case-insensitive).'
        if category
        else ""
    )

    return f"""Scan my active Reverb listings and flag any priced below the current market median.

Follow these steps:

1. Call `find_my_listings` with state="live" to fetch all active listings.{category_note}
2. For each listing, build the sold comps query: use make + " " + model if both fields are non-blank; fall back to title.
3. For each unique comps query, call `search_sold_listings` with that query.
   Results are cached -- only unique make+model combinations hit the API on first run.
4. Compute median sold price from the last 10 results per query.
   Skip listings with fewer than 3 sold comps -- note each as "insufficient data".
5. For each listing with a valid median compute: gap_pct = (median - list_price) / median * 100
6. Flag listings where gap_pct >= {min_gap_pct}.
7. For each flagged listing compute: suggested_price = median * 0.95
8. Compute days_on_market = today - published_at (fall back to created_at if published_at is absent).
9. Present flagged listings as a table: Title | Current Price | Median Sold | Gap % | Suggested Price | Days on Market
10. If no listings are flagged, report: "All active listings appear to be priced at or above market."
    Include a summary: total scanned, skipped for insufficient data.

After the table, include this note:
"Listings live more than 30 days that are already near market price may have a demand problem -- \
review condition accuracy, description quality, and photos before repricing."
"""
