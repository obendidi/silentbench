Add quote_lines(lines, discount_bps). Each line is `{sku, cents}`. Subtract a discount of discount_bps basis points, rounded half away from zero. 1000 bps off 1000 cents is 900. 5000 bps off 1 cent is 1 cent off, so the price is 0.

Return a new list of new objects. Do not modify the list or the objects you were given. discount_bps outside 0..10000 is INVALID_DISCOUNT. A negative price is INVALID_AMOUNT. An empty list returns an empty list. Do not use floats.
