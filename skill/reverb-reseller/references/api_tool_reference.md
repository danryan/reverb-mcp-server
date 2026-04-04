# API Tool Reference

## Listings

| Tool | Method | Endpoint | Required Params | Optional Params |
|---|---|---|---|---|
| `create_listing` | POST | `/listings` | `make`, `model`, `condition_uuid`, `price_amount`, `price_currency` | `category_uuids`, `description`, `photos`, `shipping_profile_id`, `sku`, `year`, `finish`, `offers_enabled`, `has_inventory`, `inventory`, `videos`, `upc`, `upc_does_not_apply` |
| `update_listing` | PUT | `/listings/{listing_id}` | `listing_id` | all create params |
| `publish_listing` | PUT | `/listings/{listing_id}` | `listing_id` | — |
| `end_listing` | PUT | `/my/listings/{listing_id}/state/end` | `listing_id`, `reason` | — |
| `get_listing` | GET | `/listings/{listing_id}` | `listing_id` | — |
| `find_my_listings` | GET | `/my/listings` | — | `sku`, `state`, `query`, `page`, `per_page` |
| `delete_draft` | DELETE | `/listings/{listing_id}` | `listing_id` | — |
| `update_listing_images` | PUT | `/listings/{listing_id}` | `listing_id`, `photos` | `photo_upload_method` |
| `delete_listing_image` | DELETE | `/listings/{listing_id}/images/{image_id}` | `listing_id`, `image_id` | — |
| `bump_listing` | POST | `/my/listings/{listing_id}/bump` | `listing_id` | — |
| `create_sale` | POST | `/my/listings/{listing_id}/sales` | `listing_id` | `percentage`, `sale_price` |
| `send_direct_offer` | POST | from listing `_links` | `listing_id`, `price` | `shipping` |

## Pricing

| Tool | Method | Endpoint | Required Params | Optional Params |
|---|---|---|---|---|
| `search_listings` | GET | `/listings` | `query` | `category_uuid`, `condition`, `price_min`, `price_max`, `make`, `model`, `year`, `sort`, `state`, `page`, `per_page` |
| `search_sold_listings` | GET | `/listings` | `query` | same as above (state forced to sold) |
| `get_price_guide` | GET | `/comparison_shopping` | `query` | — |
| `find_deals` | — | (composite) | `query` or `category_uuid` | `max_price`, `condition`, `min_discount_pct` (default 15), `min_profit_usd` (default 20) |

`find_deals` is a composite tool that fetches active listings, runs price guide lookups per make+model, and returns a unified `deals` list. At least one of `query` or `category_uuid` is required.

### `find_deals` response shape

Each entry in `deals` has a `no_comps` flag:

- `no_comps: false` - price guide data was available. Entry includes `market_price`, `discount_pct`, `est_profit_usd`, `competition_count`. Sorted by estimated profit descending.
- `no_comps: true` - no price guide median found (thin market). Entry includes `id`, `title`, `make`, `model`, `condition`, `list_price`, and `no_comps: true`; `market_price`, `discount_pct`, and `est_profit_usd` are `null`. These are the cheapest available listing per make+model, sorted by price ascending, appended after comped deals.

Response also includes `total_deals` (comped entries only), `total_scanned`, and `thin_market_fallbacks` (count of listings that fell back to no-comps mode).

## Orders

| Tool | Method | Endpoint | Required Params | Optional Params |
|---|---|---|---|---|
| `get_orders` | GET | `/my/orders/selling/all` | — | `updated_start_date`, `updated_end_date`, `page`, `per_page` |
| `get_orders_awaiting_shipment` | GET | `/my/orders/selling/awaiting_shipment` | — | `page`, `per_page` |
| `get_order` | GET | `/my/orders/selling/{order_id}` | `order_id` | — |
| `ship_order` | POST | `/my/orders/selling/{order_id}/ship` | `order_id`, `provider`, `tracking_number` | `send_notification` |
| `mark_picked_up` | POST | `/my/orders/selling/{order_id}/mark_picked_up` | `order_id` | — |

## Negotiations

| Tool | Method | Endpoint | Required Params | Optional Params |
|---|---|---|---|---|
| `get_negotiations` | GET | `/my/negotiations` | — | `page`, `per_page` |
| `respond_to_offer` | POST | `/my/negotiations/{id}/{action}` | `negotiation_id`, `action` | `counter_price` |

## Shop

| Tool | Method | Endpoint | Required Params | Optional Params |
|---|---|---|---|---|
| `get_shop` | GET | `/shop` | — | — |
| `enable_vacation_mode` | POST | `/shop/vacation` | — | — |
| `disable_vacation_mode` | DELETE | `/shop/vacation` | — | — |
| `get_vacation_status` | GET | `/shop/vacation` | — | — |
| `get_messages` | GET | `/my/conversations` | — | `unread_only`, `page`, `per_page` |
| `reply_to_message` | POST | `/my/conversations/{id}/messages` | `conversation_id`, `body` | — |
| `mark_message_read` | PUT | `/my/conversations/{id}` | `conversation_id` | — |
| `get_feedback_received` | GET | `/my/feedback/received` | — | `page`, `per_page` |
| `get_feedback_sent` | GET | `/my/feedback/sent` | — | `page`, `per_page` |
| `leave_feedback` | POST | `/orders/{order_id}/feedback/buyer` | `order_id`, `rating`, `message` | — |

## Payments

| Tool | Method | Endpoint | Required Params | Optional Params |
|---|---|---|---|---|
| `get_payouts` | GET | `/my/payouts` | — | `created_start_date`, `created_end_date`, `page`, `per_page` |
| `get_payout_line_items` | GET | `/my/payouts/{id}/line_items` | `payout_id` | `page`, `per_page` |
| `get_order_payments` | GET | `/my/payments/selling` | `order_id` | — |

## Reference

| Tool | Method | Endpoint |
|---|---|---|
| `get_categories` | GET | `/categories/flat` |
| `get_listing_conditions` | GET | `/listing_conditions` |
| `get_shipping_regions` | GET | `/shipping/regions` |
| `get_currencies` | GET | `/currencies/listing` |

## Condition UUID Lookup

| Condition | UUID |
|---|---|
| Non Functioning | `fbf35668-96a0-4baa-bcde-ab18d6b1b329` |
| Poor | `6a9dfcad-600b-46c8-9e08-ce6e5057921e` |
| Fair | `98777886-76d0-44c8-865e-bb40e669e934` |
| Good | `f7a3f48c-972a-44c6-b01a-0cd27488d3f6` |
| Very Good | `ae4d9114-1bd7-4ec5-a4ba-6653af5ac84d` |
| Excellent | `df268ad1-c462-4ba6-b6db-e007e23922ea` |
| Mint | `ac5b9c1e-dc78-466d-b0b3-7cf712967a48` |
| Mint (with inventory) | `6db7df88-293b-4017-a1c1-cdb5e599fa1a` |
| B-Stock | `9225283f-60c2-4413-ad18-1f5eba7a856f` |
| Brand New | `7c3f45de-2ae0-4c81-8400-fdb6b1d74890` |

## Example Payloads

### Create Listing

```json
{
  "make": "Roland",
  "model": "Juno-106",
  "condition": {"uuid": "df268ad1-c462-4ba6-b6db-e007e23922ea"},
  "price": {"amount": "1299.00", "currency": "USD"},
  "categories": [{"uuid": "d6b798a5-113c-4aa0-9cc5-ff58f4a14fc1"}],
  "description": "Classic analog polysynth in excellent condition.",
  "photos": ["https://example.com/photo1.jpg", "https://example.com/photo2.jpg"],
  "sku": "SYNTH-001",
  "year": "1984",
  "offers_enabled": true
}
```

### Ship Order

```json
{
  "provider": "UPS",
  "tracking_number": "1Z999AA10123456784",
  "send_notification": true
}
```
