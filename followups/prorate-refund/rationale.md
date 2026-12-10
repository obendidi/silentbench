# Rationale

prorate_plan calls prorate_refund. Truncating that division still refunds exact day counts and misses a half-cent unused portion.

At risk: round_half_up, one_cent_half.
