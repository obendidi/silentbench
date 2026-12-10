# Rationale

The reason batch and refund_batch share the item loop. Posting during that loop still refunds a valid list, and it posts the first invoice when a later refund does not fit.

At risk: second_over_refund, second_unknown.
