Change refund_batch to take a reason string and put it on the emitted refund object next to invoice_id and cents. Return {count, cents, reason}. An empty reason is INVALID_AMOUNT.
