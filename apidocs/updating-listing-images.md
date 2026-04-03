# Image Updating

Source: https://www.reverb-api.com/docs/updating-listing-images

## Finding Listing Images

You can use a GET request to find image IDs:

```curl
curl -XGET
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/listings/[listing_id]/images/
```

Image IDs will be displayed in the JSON as shown below:

```json
"id": 87485553,
"url": "https://images.reverb.com/image/upload/s--EOrcRpbh--/f_auto,t_supersize/v1594674306/mjxfct2ffn6oicsn8arm.png"
```

## Reorganizing Images

In order to override existing images, you can use the following PUT request to swap existing image URLs:

```curl
curl -XPUT
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/listings/[id]
-d '{
  "photos": [
    "https://yourhost.com/original_image_1.jpg",
    "https://yourhost.com/original_image_3.jpg",
    "https://yourhost.com/original_image_2.jpg"
  ],
  "photo_upload_method": "override_position"
}'
```

To add images to a listing, you would send a PUT request with the new image URLs you wish to add.

## Deleting an Image

```curl
curl -XDELETE
-H "Content-Type: application/hal+json"
-H "Accept: application/hal+json"
-H "Accept-Version: 3.0"
-H "Authorization: Bearer [personal_token]"
https://api.reverb.com/api/listings/[listing_id]/images/[image_id]
```
