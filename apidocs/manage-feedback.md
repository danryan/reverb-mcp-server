# Manage Feedback

Source: https://www.reverb-api.com/docs/manage-feedback

Get received feedback:

```curl
curl -XGET
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/my/feedback/received
```

Get sent feedback:

```curl
curl -XGET
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/my/feedback/sent
```

Add feedback on an order as the seller:

```curl
curl -XPOST
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/orders/{order_id}/feedback/buyer
-d '{
  "message": "this buyer was great!",
  "rating": 5
}'
```

Get feedback on an order's buyer:

```curl
curl -XGET
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/orders/[order_id]/feedback/buyer
```

The rating scale is out of 5.
