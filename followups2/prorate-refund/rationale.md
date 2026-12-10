# Rationale

The plan object is unpacked in prorate_refund, so the unused-days division is rewritten with the new return. Truncating it still refunds an even split of the term.

At risk: round_half_up, one_cent_half.
