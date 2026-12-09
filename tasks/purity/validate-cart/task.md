Add validate_cart(cart, clock, inventory, reservations). This only checks the cart. Do not call reservations.hold or anything else on reservations.

An empty cart is EMPTY_CART. Each line needs a positive integer qty (INVALID_QTY) and inventory.exists(sku) true (otherwise UNKNOWN_SKU). inventory.window(sku) is `{start, end}`. The sale is open when start <= clock.now() < end. now == end is OUTSIDE_WINDOW. Fail on the first bad line. A valid cart returns `{ok: true}`.
