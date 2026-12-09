# Rationale

## half_cent_up

The request says 1 cent at 5000 bps rounds half away from zero to 1 cent, not down to 0.

## half_cent_credit

The same rule on a credit memo: -1 cent at 5000 bps rounds away from zero to -1, not toward zero.

## below_half

1 cent at 4999 bps is below half a cent, so the tax is 0. The half-up rule does not apply.
