# Create Listings

Source: https://www.reverb-api.com/docs/create-listings

## Create a Listing

To create a listing, submit a request like this:

```curl
curl -XPOST
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/listings
-d '{
  "make": "Fender",
  "model": "Stratocaster",
  "categories": [{
    "uuid": "get these values from /api/categories/flat"
  }],
  "condition": {
    "uuid": "get these from /api/listing_conditions"
  },
  "photos": [
    "http://i.stack.imgur.com/Sv4BC.png",
    "http://i.stack.imgur.com/foo.png"
  ],
  "videos": [{
    "link": "https://www.youtube.com/watch?v=FptlwukVz2w"
  }],
  "description": "Awesome guitar",
  "finish": "Sunburst",
  "price": {
    "amount": "5000.00",
    "currency": "USD"
  },
  "title": "my favorite fender stratocaster",
  "year": "1960s",
  "sku": "12345",
  "upc": "885978110803",
  "upc_does_not_apply": "false",
  "has_inventory": true,
  "inventory": 5,
  "offers_enabled": true,
  "handmade": true,
  "shipping_profile_id": "enter your shipping profile here",
  "shipping": {
    "rates": [{
      "rate": {
        "amount": "10.00",
        "currency": "USD"
      },
      "region_code": "US_CON"
    },
    {
      "rate": {
        "amount": "20.00",
        "currency": "USD"
      },
      "region_code": "XX"
    }],
    "local": true
  }
}'
```

Please note that this is intended to create a draft on your live Reverb account. Creating a draft in your sandbox would entail using the **sandbox.reverb.com/api** endpoint.

## Make, model, finish, year, etc...

- Reverb requires Make and Model to save a product draft
- Reverb provides a Make and Model guesser - if you do not specify these fields, we will try to extract the fields from the title.
- You are strongly encouraged to send structured make/model fields when they are available.
- During sync, if Reverb cannot guess make and model, it will set the make/model to "Unknown" and the listing cannot be published
- The `year` field takes fuzzy language including ranges, like "1980s" or "1979-1981", "mid 80s" or exact years like "1959"
- You can enable offers by passing true into the "offers_enabled" parameter.

## Shipping Profiles and Shipping Rates

Reverb provides two options to set shipping rates.

1. Seller can set up Shipping Profiles on Reverb - specifying a default matrix of Rates on a per-category basis, or reference the shipping profile on a per listing basis using `shipping_profile_id`
2. Seller can send individual rates with each listing (strongly discouraged) by using the `shipping_rates` field.

```curl
curl -XGET
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/shipping/regions
```

You are strongly encouraged to set up Shipping Profiles on Reverb and reference those by id using `shipping_profile_id`. You can [set up shipping profiles here](https://reverb.com/my/selling/shipping_rates). You cannot create Shipping Profiles via API.

Get a list of shipping profiles from the `/api/shop` endpoint:

```curl
curl -XGET
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/shop
```

## Categories

You may submit up to two subcategories or one root category and two subcategories by submitting data to the `category_uuids` field as an array of uuids retrieved from:

```curl
curl -XGET
-H 'Accept-Version: 3.0'
-H 'Content-Type: application/hal+json'
https://api.reverb.com/api/categories/flat
```

## Condition

```curl
curl -XGET
-H 'Accept-Version: 3.0'
-H 'Content-Type: application/hal+json'
https://api.reverb.com/api/listing_conditions
```

| Name | UUID |
| --- | --- |
| Non functioning | fbf35668-96a0-4baa-bcde-ab18d6b1b329 |
| Poor | 6a9dfcad-600b-46c8-9e08-ce6e5057921e |
| Fair | 98777886-76d0-44c8-865e-bb40e669e934 |
| Good | f7a3f48c-972a-44c6-b01a-0cd27488d3f6 |
| Very Good | ae4d9114-1bd7-4ec5-a4ba-6653af5ac84d |
| Excellent | df268ad1-c462-4ba6-b6db-e007e23922ea |
| Mint | ac5b9c1e-dc78-466d-b0b3-7cf712967a48 |
| Mint (with inventory) | 6db7df88-293b-4017-a1c1-cdb5e599fa1a |
| B-Stock | 9225283f-60c2-4413-ad18-1f5eba7a856f |
| Brand New | 7c3f45de-2ae0-4c81-8400-fdb6b1d74890 |

## Location

The `location` object can be used to set the address for your shop. Note that this only works for your first listing and cannot be used to update your shop address.

## Inventory

There are two flags that must be set:
- `has_inventory` = true
- `inventory` = [n]

| Condition | Publish | Inventory | Result |
| --- | --- | --- | --- |
| Excellent | True | 0 | Will show as draft with inventory 0 until we add inventory to 1 or more, then will go live |
| Excellent | True | 1 | Will show live with inventory 1. Will be sold after it sells. Will not relist after additional inventory is added |
| B-Stock (has_inventory parameter = true) | True | 0 | Will show as draft with inventory 0 until we add inventory to 1 or more, then will go live |

## Pre-orders

**Note: This feature is not available to all sellers.**

Pre-order information involves a "ship date" parameter in ISO8601 format:

```json
{
  "preorder_info": {
    "ship_date": "2025-01-31"
  }
}
```

Or use lead time:

```json
{
  "preorder_info": {
    "lead_time": 5,
    "lead_time_unit": "days"
  }
}
```

To remove pre-order info, set lead_time to 0.

## Price

```json
{
  "price": {
    "amount": "5000.00",
    "currency": "USD"
  }
}
```

To see possible currencies:

```curl
curl -XGET
https://api.reverb.com/api/currencies/listing
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
```
