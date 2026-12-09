reserve_one already reserves a single line and commits it immediately. Other callers depend on that, so leave it alone.

Add reserve_order(lines, stock) for a whole order. lines are `{sku, qty}`. Use stock.get_available(sku), which returns the available units or null for an unknown sku, and stock.commit(sku, qty) to commit.

Walk the lines in order. qty must be a positive integer (INVALID_QTY). Unknown sku is UNKNOWN_SKU. Not enough stock is INSUFFICIENT. If any line fails, commit nothing for the order. If every line is valid, commit them in order and return `{reserved: [{sku, qty}, ...]}` for those lines.

The first failing line is the error you raise. Do not commit earlier lines and then undo them; check first.
