price_one(sku, cents, catalog) updates one SKU immediately. Keep that behavior; the product page still calls it.

Add publish_list(updates, catalog) where updates are `{sku, cents}`. catalog.get_sku(sku) is true when the SKU exists. catalog.set_price(sku, cents) writes the price. cents is a non-negative integer; otherwise INVALID_PRICE. A missing SKU is UNKNOWN_SKU.

publish_list must check every update before writing any price. If one SKU is missing or one price is invalid, leave every price unchanged. When the list is valid, write the prices in order and return `{updated: n}`.
