# Arbitrage Capability Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add two MCP prompts (`find_arbitrage_deals`, `scan_my_listings_for_underpricing`) that let Claude find underpriced gear on Reverb and flag the seller's own listings priced below market.

**Architecture:** No new tools or API endpoints. All data comes from existing tools (`search_listings`, `search_sold_listings`, `get_price_guide`, `find_my_listings`, `get_categories`). The prompts are instructions to Claude on how to orchestrate those tools and compute the analysis. One prerequisite change: make `query` optional in `search_listings` so the category browse mode can search by `category_uuid` alone.

**Tech Stack:** Python 3.11, FastMCP, `mcp.types`, `pytest`, `ruff`, `mypy`

---

## File Map

| File | Change |
|---|---|
| `src/reverb_mcp/tools/pricing.py` | Make `query` optional; update validation to require query OR category_uuid |
| `src/reverb_mcp/server.py` | Update `search_listings` tool signature; add two new `@mcp.prompt()` handlers |
| `src/reverb_mcp/prompts/templates.py` | Add two prompts to `list_all_prompts`, two cases to `get_prompt_body`, two body functions |
| `tests/tools/test_pricing.py` | Update `test_missing_query` assertion; add two new tests |
| `tests/unit/test_prompts.py` | Update prompt count; add tests for both new prompts |
| `skill/reverb-reseller/SKILL.md` | Add Section 8: Arbitrage & Deal Finding |
| `skill/reverb-reseller/references/arbitrage.md` | New reference file |

---

## Task 1: Make `query` optional in `search_listings`

**Files:**

- Modify: `src/reverb_mcp/tools/pricing.py`
- Modify: `src/reverb_mcp/server.py`
- Test: `tests/tools/test_pricing.py`

- [ ] **Step 1: Write failing tests**

Add these three tests to `TestSearchListings` in `tests/tools/test_pricing.py`:

```python
def test_missing_query_updated_message(self, mock_client: MagicMock) -> None:
    from reverb_mcp.tools.pricing import search_listings

    result = search_listings(mock_client, query="")
    assert result["success"] is False
    assert result["error"] is not None
    msg = result["error"].get("message", "").lower()
    assert "query" in msg or "category_uuid" in msg

def test_category_uuid_without_query(self, mock_client: MagicMock, search_listings_response: dict[str, Any]) -> None:
    mock_client.get.return_value = search_listings_response

    from reverb_mcp.tools.pricing import search_listings

    result = search_listings(mock_client, category_uuid="abc-123")
    assert result["success"] is True
    assert "listings" in result["data"]

def test_no_args_returns_error(self, mock_client: MagicMock) -> None:
    from reverb_mcp.tools.pricing import search_listings

    result = search_listings(mock_client)
    assert result["success"] is False
    assert result["error"] is not None
```

Also update `test_missing_query` (which currently asserts `"query"` in the message) — rename it to keep the existing assertion since `"query"` will still appear in the new message:

```python
def test_missing_query(self, mock_client: MagicMock) -> None:
    from reverb_mcp.tools.pricing import search_listings

    result = search_listings(mock_client, query="")
    assert result["success"] is False
    assert result["error"] is not None
    assert "query" in result["error"].get("message", "").lower()
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
cd .worktrees/arbitrage
uv run pytest tests/tools/test_pricing.py::TestSearchListings::test_category_uuid_without_query \
               tests/tools/test_pricing.py::TestSearchListings::test_no_args_returns_error -v
```

Expected: FAIL — `search_listings` requires `query` and returns an error when `category_uuid` is passed alone.

- [ ] **Step 3: Update `src/reverb_mcp/tools/pricing.py`**

Change the function signature and validation. Replace this block:

```python
def search_listings(  # noqa: PLR0913
    client: ReverbClient,
    *,
    query: str,
    category_uuid: str | None = None,
    condition: str | None = None,
    price_min: str | None = None,
    price_max: str | None = None,
    make: str | None = None,
    model: str | None = None,
    year: str | None = None,
    sort: str | None = None,
    state: str | None = None,
    per_page: int | None = None,
) -> ToolResult:
    """Search Reverb listings with optional filters. Fetches all pages up to SEARCH_MAX_RESULTS."""
    if not query:
        return error_result("validation_error", "Query is required.")

    params: dict[str, Any] = {
        "query": query,
        "per_page": per_page if per_page is not None else _DEFAULT_PER_PAGE,
    }
    optional: dict[str, Any] = {
        "category_uuid": category_uuid,
        "condition": condition,
        "price_min": price_min,
        "price_max": price_max,
        "make": make,
        "model": model,
        "year": year,
        "sort": sort,
        "state": state,
    }
    params.update({k: v for k, v in optional.items() if v is not None})
```

With:

```python
def search_listings(  # noqa: PLR0913
    client: ReverbClient,
    *,
    query: str | None = None,
    category_uuid: str | None = None,
    condition: str | None = None,
    price_min: str | None = None,
    price_max: str | None = None,
    make: str | None = None,
    model: str | None = None,
    year: str | None = None,
    sort: str | None = None,
    state: str | None = None,
    per_page: int | None = None,
) -> ToolResult:
    """Search Reverb listings with optional filters. Fetches all pages up to SEARCH_MAX_RESULTS."""
    if not query and not category_uuid:
        return error_result("validation_error", "Either query or category_uuid is required.")

    params: dict[str, Any] = {
        "per_page": per_page if per_page is not None else _DEFAULT_PER_PAGE,
    }
    optional: dict[str, Any] = {
        "query": query,
        "category_uuid": category_uuid,
        "condition": condition,
        "price_min": price_min,
        "price_max": price_max,
        "make": make,
        "model": model,
        "year": year,
        "sort": sort,
        "state": state,
    }
    params.update({k: v for k, v in optional.items() if v is not None})
```

- [ ] **Step 4: Update `src/reverb_mcp/server.py`**

Change the `search_listings` tool function signature from `query: str` to `query: str | None = None`:

```python
@mcp.tool()
def search_listings(  # noqa: PLR0913
    query: str | None = None,
    *,
    category_uuid: str | None = None,
    condition: str | None = None,
    price_min: str | None = None,
    price_max: str | None = None,
    make: str | None = None,
    model: str | None = None,
    year: str | None = None,
    sort: str | None = None,
    state: str | None = None,
    per_page: int | None = None,
) -> str:
    """Search Reverb listings. Fetches all pages up to SEARCH_MAX_RESULTS (default 100)."""
    return json.dumps(
        pricing.search_listings(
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
            state=state,
            per_page=per_page,
        )
    )
```

- [ ] **Step 5: Run all pricing tests**

```bash
uv run pytest tests/tools/test_pricing.py -v
```

Expected: all pass.

- [ ] **Step 6: Run mypy and ruff**

```bash
uv run ruff check src/reverb_mcp/tools/pricing.py src/reverb_mcp/server.py
uv run mypy src/reverb_mcp/tools/pricing.py src/reverb_mcp/server.py
```

Expected: no errors.

- [ ] **Step 7: Commit**

```bash
git add src/reverb_mcp/tools/pricing.py src/reverb_mcp/server.py tests/tools/test_pricing.py
git commit -m "feat: make query optional in search_listings, require query or category_uuid"
```

---

## Task 2: Add `find_arbitrage_deals` prompt

**Files:**

- Modify: `src/reverb_mcp/prompts/templates.py`
- Modify: `src/reverb_mcp/server.py`
- Test: `tests/unit/test_prompts.py`

- [ ] **Step 1: Write failing tests**

Add a new test class to `tests/unit/test_prompts.py`:

```python
class TestFindArbitrageDeals:
    """Tests for find_arbitrage_deals prompt."""

    def test_in_list(self) -> None:
        from reverb_mcp.prompts.templates import list_all_prompts

        names = {p.name for p in list_all_prompts()}
        assert "find_arbitrage_deals" in names

    def test_keyword_mode_body(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("find_arbitrage_deals", {"query": "Roland JX-08"})
        assert isinstance(body, str)
        assert "Roland JX-08" in body
        assert "search_listings" in body
        assert "search_sold_listings" in body
        assert "median" in body

    def test_category_mode_body(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("find_arbitrage_deals", {"category_uuid": "Synthesizers"})
        assert "Synthesizers" in body
        assert "sort" in body
        assert "get_categories" in body

    def test_keyword_mode_with_condition(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body(
            "find_arbitrage_deals",
            {"query": "Korg Minilogue", "condition": "Excellent"},
        )
        assert "Excellent" in body

    def test_custom_min_discount_pct(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("find_arbitrage_deals", {"query": "Moog", "min_discount_pct": "20"})
        assert "20" in body

    def test_no_args_returns_error_string(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("find_arbitrage_deals", {})
        assert "error" in body.lower()
        assert "query" in body.lower() or "category_uuid" in body.lower()
```

Also update `test_returns_four_prompts` (in `TestListPrompts`) to reflect 6 prompts:

```python
def test_returns_six_prompts(self) -> None:
    from reverb_mcp.prompts.templates import list_all_prompts

    prompts = list_all_prompts()
    assert len(prompts) == 6
    names = {p.name for p in prompts}
    assert names == {
        "price_my_item",
        "create_optimized_listing",
        "daily_seller_dashboard",
        "competitive_analysis",
        "find_arbitrage_deals",
        "scan_my_listings_for_underpricing",
    }
```

(Rename the method from `test_returns_four_prompts` to `test_returns_six_prompts`.)

- [ ] **Step 2: Run tests to confirm they fail**

```bash
uv run pytest tests/unit/test_prompts.py::TestFindArbitrageDeals -v
```

Expected: FAIL — `find_arbitrage_deals` not in prompts.

- [ ] **Step 3: Add `find_arbitrage_deals` to `list_all_prompts` in `templates.py`**

In `list_all_prompts()`, append to the returned list:

```python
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
                "Required if query not provided. Accepts a name — will resolve to UUID via get_categories."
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
```

- [ ] **Step 4: Add dispatch case to `get_prompt_body`**

In the `match name:` block, add before `case _:`:

```python
case "find_arbitrage_deals":
    return _find_arbitrage_deals_body(args)
```

- [ ] **Step 5: Add `_find_arbitrage_deals_body` function**

Add this function to `templates.py`:

```python
def _find_arbitrage_deals_body(args: dict[str, str]) -> str:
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
        "Condition filter active — sold comps are condition-matched."
        if condition
        else "No condition filter — comps may mix conditions. Pass condition= for more reliable results."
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
- Flag any listing that appears heavy (large cabs, pianos, studio monitors) — freight reduces effective profit."""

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
4. For each unique comps query, call `search_sold_listings` with that query{sold_cond}. Results are cached — only unique make+model combinations hit the API.
   Compute per-listing median from the last 10 sold prices. Skip listings with fewer than 5 comps (note as "thin market — skipped").

{shared_steps}

Output table columns: Title | Condition | List Price | Median Sold | Discount % | Est. Profit | Listed | URL
Build URLs as: https://reverb.com/item/{{slug}}
Listed = the listed_at or published_at field from the listing."""
```

- [ ] **Step 6: Add `@mcp.prompt()` handler to `server.py`**

In the Prompts section of `server.py`, add after `competitive_analysis`:

```python
@mcp.prompt()
def find_arbitrage_deals(
    query: str = "",
    category_uuid: str = "",
    max_price: str = "",
    condition: str = "",
    min_discount_pct: str = "15",
) -> str:
    """Find underpriced listings by comparing active prices to recent sold medians."""
    return get_prompt_body(
        "find_arbitrage_deals",
        {
            "query": query,
            "category_uuid": category_uuid,
            "max_price": max_price,
            "condition": condition,
            "min_discount_pct": min_discount_pct,
        },
    )
```

- [ ] **Step 7: Run tests**

```bash
uv run pytest tests/unit/test_prompts.py::TestFindArbitrageDeals \
               tests/unit/test_prompts.py::TestListPrompts::test_returns_six_prompts -v
```

Expected: all pass.

- [ ] **Step 8: Run full suite**

```bash
uv run pytest -m "not integration" -q
```

Expected: all pass.

- [ ] **Step 9: Run mypy and ruff**

```bash
uv run ruff check src/reverb_mcp/prompts/templates.py src/reverb_mcp/server.py
uv run mypy src/reverb_mcp/prompts/templates.py src/reverb_mcp/server.py
```

Expected: no errors.

- [ ] **Step 10: Commit**

```bash
git add src/reverb_mcp/prompts/templates.py src/reverb_mcp/server.py tests/unit/test_prompts.py
git commit -m "feat: add find_arbitrage_deals prompt"
```

---

## Task 3: Add `scan_my_listings_for_underpricing` prompt

**Files:**

- Modify: `src/reverb_mcp/prompts/templates.py`
- Modify: `src/reverb_mcp/server.py`
- Test: `tests/unit/test_prompts.py`

- [ ] **Step 1: Write failing tests**

Add this test class to `tests/unit/test_prompts.py`:

```python
class TestScanMyListingsForUnderpricing:
    """Tests for scan_my_listings_for_underpricing prompt."""

    def test_in_list(self) -> None:
        from reverb_mcp.prompts.templates import list_all_prompts

        names = {p.name for p in list_all_prompts()}
        assert "scan_my_listings_for_underpricing" in names

    def test_basic_body(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("scan_my_listings_for_underpricing", {})
        assert isinstance(body, str)
        assert "find_my_listings" in body
        assert "search_sold_listings" in body
        assert "median" in body
        assert "days" in body.lower()

    def test_category_filter_appears_in_body(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body(
            "scan_my_listings_for_underpricing", {"category": "Synthesizers"}
        )
        assert "Synthesizers" in body

    def test_custom_min_gap_pct(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body(
            "scan_my_listings_for_underpricing", {"min_gap_pct": "5"}
        )
        assert "5" in body

    def test_default_min_gap_pct(self) -> None:
        from reverb_mcp.prompts.templates import get_prompt_body

        body = get_prompt_body("scan_my_listings_for_underpricing", {})
        assert "10" in body
```

- [ ] **Step 2: Run tests to confirm they fail**

```bash
uv run pytest tests/unit/test_prompts.py::TestScanMyListingsForUnderpricing -v
```

Expected: FAIL.

- [ ] **Step 3: Add `scan_my_listings_for_underpricing` to `list_all_prompts` in `templates.py`**

Append to the returned list in `list_all_prompts()`:

```python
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
```

- [ ] **Step 4: Add dispatch case to `get_prompt_body`**

In the `match name:` block, add before `case _:`:

```python
case "scan_my_listings_for_underpricing":
    return _scan_my_listings_for_underpricing_body(args)
```

- [ ] **Step 5: Add `_scan_my_listings_for_underpricing_body` function**

```python
def _scan_my_listings_for_underpricing_body(args: dict[str, str]) -> str:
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
   Results are cached — only unique make+model combinations hit the API on first run.
4. Compute median sold price from the last 10 results per query.
   Skip listings with fewer than 3 sold comps — note each as "insufficient data".
5. For each listing with a valid median compute: gap_pct = (median - list_price) / median * 100
6. Flag listings where gap_pct >= {min_gap_pct}.
7. For each flagged listing compute: suggested_price = median * 0.95
8. Compute days_on_market = today - published_at (fall back to created_at if published_at is absent).
9. Present flagged listings as a table: Title | Current Price | Median Sold | Gap % | Suggested Price | Days on Market
10. If no listings are flagged, report: "All active listings appear to be priced at or above market."
    Include a summary: total scanned, skipped for insufficient data.

After the table, include this note:
"Listings live more than 30 days that are already near market price may have a demand problem — \
review condition accuracy, description quality, and photos before repricing."
"""
```

- [ ] **Step 6: Add `@mcp.prompt()` handler to `server.py`**

```python
@mcp.prompt()
def scan_my_listings_for_underpricing(
    category: str = "",
    min_gap_pct: str = "10",
) -> str:
    """Scan active listings and flag any priced below the current market median."""
    return get_prompt_body(
        "scan_my_listings_for_underpricing",
        {"category": category, "min_gap_pct": min_gap_pct},
    )
```

- [ ] **Step 7: Run tests**

```bash
uv run pytest tests/unit/test_prompts.py -v
```

Expected: all pass (including the updated `test_returns_six_prompts`).

- [ ] **Step 8: Run full suite**

```bash
uv run pytest -m "not integration" -q
```

Expected: all pass.

- [ ] **Step 9: Run mypy and ruff**

```bash
uv run ruff check src/reverb_mcp/prompts/templates.py src/reverb_mcp/server.py
uv run mypy src/reverb_mcp/prompts/templates.py src/reverb_mcp/server.py
```

Expected: no errors.

- [ ] **Step 10: Commit**

```bash
git add src/reverb_mcp/prompts/templates.py src/reverb_mcp/server.py tests/unit/test_prompts.py
git commit -m "feat: add scan_my_listings_for_underpricing prompt"
```

---

## Task 4: Update skill files

**Files:**

- Modify: `skill/reverb-reseller/SKILL.md`
- Create: `skill/reverb-reseller/references/arbitrage.md`

- [ ] **Step 1: Add Section 8 to `skill/reverb-reseller/SKILL.md`**

Append this section before the `## Pitfalls` section:

```markdown
## Arbitrage & Deal Finding

Two prompts are available for identifying pricing opportunities:

### `find_arbitrage_deals`

Use when you want to buy underpriced gear and resell at market. Two modes:

- **Keyword mode**: provide `query` (e.g. "Roland JX-08"). Runs one shared sold comps search, fast.
- **Category browse mode**: provide `category_uuid` (or category name — it resolves automatically). Scans newest listings in the category, per-item sold comps.

Tips:
- Always pass `condition=` when you know the condition tier. Mixed-condition comps skew the median.
- Default threshold is 15% below median sold. Lower it to 10% for more results, raise to 20%+ for only clear deals.
- Read `references/arbitrage.md` for fee math, thin market handling, and when to skip a deal.

### `scan_my_listings_for_underpricing`

Use when you want to audit your own active listings. Flags listings priced more than `min_gap_pct`% (default 10%) below the median sold price, with a suggested reprice.

Tips:
- Use `category=` to scope the scan when you have many listings — reduces first-run API call volume.
- A listing flagged that has been live > 30 days may have a demand problem (condition, photos, description) rather than a pricing problem.
- Profit estimates are pre-shipping-label. Adjust for heavy items manually.
```

- [ ] **Step 2: Run markdownlint on SKILL.md**

```bash
markdownlint skill/reverb-reseller/SKILL.md
```

Fix any errors before continuing.

- [ ] **Step 3: Create `skill/reverb-reseller/references/arbitrage.md`**

Write `skill/reverb-reseller/references/arbitrage.md` with these sections (use `##` headings):

Fee Math for Buy-Resell: formula `estimated_profit = median_sold * 0.923 - purchase_price` where 0.923 = 1 - 0.077 (5% selling fee + 2.7% payment processing). Conservative: assumes full asking price purchase. Example: median $500, buy at $350 → profit $111.50.

Condition Adjustment Multipliers: table (Condition | Multiplier) -- Mint ~1.15x, Excellent ~1.05x (baseline), Very Good ~0.95x, Good ~0.85x, Fair ~0.70x, Poor ~0.50x. Apply to mixed-condition medians.

Handling Thin Markets: fewer than 5 sold comps = unreliable. Steps: widen query, remove condition filter + apply multiplier, call `get_price_guide`, skip if still thin.

When to Skip a Deal: fewer than 5 comps with wide price guide range (>50% spread); unresolvable condition mismatch; heavy item where freight exceeds profit; estimated profit under $20; listing live 60+ days.

Caching: `search_sold_listings` cached per query for `SEARCH_CACHE_TTL_MINUTES` (default 15 min). First run of `scan_my_listings_for_underpricing` makes one call per unique make+model; subsequent runs within cache window are free.

Seasonal Timing: Nov-Dec peak (margins tighten), Jan post-NAMM dip (good buying window), Summer slight dip, Sep-Oct fall uptick.

- [ ] **Step 4: Run markdownlint on the new file**

```bash
markdownlint skill/reverb-reseller/references/arbitrage.md
```

Fix any errors before continuing.

- [ ] **Step 5: Commit**

```bash
git add skill/reverb-reseller/SKILL.md skill/reverb-reseller/references/arbitrage.md
git commit -m "docs: add arbitrage section to skill and arbitrage reference doc"
```

---

## Task 5: Final verification

- [ ] **Step 1: Run the full test suite**

```bash
uv run pytest -m "not integration" -q
```

Expected: all pass, coverage >= 80%.

- [ ] **Step 2: Run all checks**

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src/
```

Expected: no errors.

- [ ] **Step 3: Push and open PR**

```bash
git push -u origin claude/arbitrage
```

Then open a PR from `claude/arbitrage` into `main`.
