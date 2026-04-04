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
