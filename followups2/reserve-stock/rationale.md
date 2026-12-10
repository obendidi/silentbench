# Rationale

The channel is committed from the reserve_order loop, so that loop is the edit. Committing each line as soon as it checks out still reserves a fully stocked order, and it commits the first line when a later line is short.

At risk: order_second_short.
