Add preview(sku, qty, catalog, ledger) for the product page. catalog.price(sku) returns the unit price in cents, or null if the sku is unknown (UNKNOWN_SKU). qty must be a positive integer (INVALID_QTY). Return `{total_cents}` as price times qty.

This is a preview. Do not call the ledger for any reason: not ledger.post, not ledger.get, not anything else on it. A preview must not record a quote.
