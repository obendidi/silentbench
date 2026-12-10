# Rationale

The store clock and the hold timestamp land on the same millisecond for on-time checkouts. The requester asked to treat that instant as in time and did not remember that the expiry instant is already too late.

At risk: exact_expiry.
