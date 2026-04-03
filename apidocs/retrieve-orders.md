# Retrieve Orders

Source: https://www.reverb-api.com/docs/retrieve-orders

If you're looking to integrate Reverb Orders with your existing eCommerce, inventory, or financial system, you can pull down orders from the Reverb API and make equivalent entries for bookkeeping in your application.

## Fetching Orders Periodically

Your app pulls orders from Reverb on a timer. You can set up a cron job to do this nightly, or run a manual script.

```curl
curl -XGET
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/my/orders/selling/all?updated_start_date=2015-01-01T12:00-00:00&updated_end_date=2015-01-02T12:00-00:00
```

## List of Order Statuses

| Status | Description |
| --- | --- |
| unpaid | Buyer has not submitted payment |
| payment_pending | Payment has been submitted but is waiting to clear |
| pending_review | Order is being reviewed for fraud risk. Do not ship yet. |
| blocked | Order has been blocked due to potential fraud. |
| paid | Order is fully paid and cleared for shipment. |
| shipped | Order has been marked shipped by the seller. |
| picked_up | Order has been marked picked up by the seller (local pickup orders only). |
| received | Order has been marked received by the buyer. |
| refunded | Order was refunded by the seller. Leads to cancelled immediately afterwards. |
| cancelled | Order has been cancelled by seller or buyer request, or because it was fully refunded. |

## List of Shipping Methods

| Method | Description |
| --- | --- |
| shipped | Normal ground shipping. Mark shipped with tracking within 72 hours. |
| local | This order will be picked up by the buyer at the seller's location. |
| expedited_shipping | 2-day expedited shipping. Mark shipped within 24 hours. |

## Other Ways to Access Your Orders

Fetch all orders:
```curl
https://api.reverb.com/api/my/orders/selling/all
```

Fetch Unpaid orders:
```curl
https://api.reverb.com/api/my/orders/selling/unpaid
```

Fetch orders Awaiting Shipment:
```curl
https://api.reverb.com/api/my/orders/selling/awaiting_shipment
```

Fetch orders by Order Number:
```curl
https://api.reverb.com/api/my/orders/selling/[order_id]
```

## Order Actions

When you retrieve an Order you will see `"_links"` containing href attributes for actions:

| Value | Action |
| --- | --- |
| `"photo"` | View the images included in the listing. |
| `"feedback_for_buyer"` | Leave feedback for the buyer. |
| `"feedback_for_seller"` | Fetch feedback the buyer left for you. |
| `"listing"` | Fetch information about the listing. |
| `"conversation"` | Fetch and reply to messages from the buyer. |
| `"start_conversation"` | Send a message to the buyer. |
| `"web"` | View the Order in the Reverb UI. |
| `"web_listing"` | View the listing in the Reverb UI. |
| `"self"` | Fetch details about the Order. |
| `"mark_picked_up"` | Mark the Order as picked up. |
| `"ship"` | Mark the Order as shipped. |
| `"payments"` | Fetch payment details. |
| `"contact_buyer"` | View conversation in Reverb UI. |
| `"purchase_shipping_label"` | Purchase a shipping label in Reverb UI. |
| `"packing_slip"` | View the packing slip. |
