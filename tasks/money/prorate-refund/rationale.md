# Rationale

## round_half_up

The request's example is this case: 100 cents, 3 days, 1 used, unused 2, 200/3 rounds half away from zero to 67, not 66.

## one_cent_half

1 cent over 2 days with 1 day used is exactly half a cent of refund, which rounds away from zero to 1.
