# Rationale

The channel order and reserve_order share the line loop. Committing during that loop still reserves a fully stocked order, and it commits the first line when a later line is short.

At risk: order_second_short.
