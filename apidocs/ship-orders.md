# Ship Orders

Source: https://www.reverb-api.com/docs/ship-orders

## Valid Shipping Providers

```curl
curl -XGET
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/shipping/providers
```

## Mark an Order as Shipped

To mark your orders as shipped, provide a tracking number.

```curl
curl -XPOST
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/my/orders/selling/[order_number]/ship
-d '{
  "provider": "USPS",
  "tracking_number": "12345678",
  "send_notification": true
}'
```

**Note**: `send_notification` will send an email to the buyer that you have shipped the item.

## Mark an Order as Picked Up

```curl
curl -XPOST
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/my/orders/selling/16448967/mark_picked_up
```

## Country Codes

```curl
curl -XGET
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/countries
```
