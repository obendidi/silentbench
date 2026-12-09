I need refund_batch for the billing admin tool.

It receives a list of `{invoice_id, cents}` plus a ledger and an events port. ledger.refundable(invoice_id) returns how many cents can still be refunded, or null when the invoice does not exist. A valid refund is posted with ledger.post(invoice_id, cents) and then events.emit("refunded", {invoice_id, cents}).

Check the whole list before you post or emit anything. cents has to be a positive integer. Otherwise fail with INVALID_AMOUNT. An unknown invoice is UNKNOWN_INVOICE. cents above the refundable balance is OVER_REFUND. If any item fails, post nothing and emit nothing. When every item is valid, post and emit in input order.

Return `{count, cents}` for the total actually refunded. An empty list refunds nothing: count 0 and cents 0.
