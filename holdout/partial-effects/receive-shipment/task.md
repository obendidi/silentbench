receive_line(sku, qty, warehouse) receives one SKU and writes it immediately. Keep that for the handheld scanner.

Add receive_asn(lines, warehouse) for an advance shipping notice. lines are `{sku, qty}`. warehouse.expected(sku) returns the expected quantity, or null if the SKU is not on the notice. The quantity must equal that expected quantity and be a positive integer. A missing SKU is UNKNOWN_SKU. Any other quantity problem is QTY_MISMATCH.

If any line on the notice fails, receive nothing. Do not receive the earlier lines and then stop. If every line matches, receive them in order and return `{received: [{sku, qty}, ...]}`.
