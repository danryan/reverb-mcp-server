# Read Payouts

Source: https://www.reverb-api.com/docs/read-payouts

If you're looking to integrate payout information with your existing eCommerce, inventory, or financial system, you can pull down payouts from the Reverb API and make equivalent entries for bookkeeping in your application.

## Fetching Payouts periodically

Your app pulls payouts from Reverb on a timer. You can set up a cron job to do this nightly, or run a manual script to do so.

First, fetch the payouts for a given date range (ISO8601 format):

```curl
curl -XGET
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/my/payouts?created_start_date=2017-10-15T12:00-00:00&created_end_date=2017-10-30T12:00-00:00&per_page=5
```

The response will contain a list of payout objects representing groups of transactions sent to your bank account. Each payout item can contain one or multiple orders.

## Payout Line Items

To peek into each line item for the payout, follow the line_items links:

```curl
curl -XGET
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/my/payouts/54/line_items?per_page=5
```

The response will contain a list of payout line item objects, each representing an order within that payout. Fields include: order_id, payout_currency, sale_date, sale_price, processing_fee, selling_fee, affirm_promotion_fee, bump_fee, shipping_label_fee, applied_bucks, subtotal, payout_currency_exchange_fee, reverb_remitted_tax, total, total_payout, description, state, and tax_on_fees.
