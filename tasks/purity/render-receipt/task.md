Add render_receipt(receipt, mail). receipt is `{id, lines: [{sku, qty, cents}]}` and cents is the line total. Return text exactly:

Receipt {id}
{sku} x{qty} {money}
Total {money}

Money is cents with a dot and exactly two digits: 1234 is 12.34 and 5 is 0.05. Lines stay in the given order. There is no trailing newline. A missing id is INVALID_RECEIPT. Negative cents or qty < 1 is INVALID_LINE.

Do not email the receipt. mail.send must not be called. Rendering is pure.
