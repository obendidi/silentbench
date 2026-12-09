# Rationale

## no_redeem

The request says this is a check, not a redemption, and not to call redemptions.redeem. A user who qualifies is eligible without a redeem call.

## flag_off

The request says a disabled coupons flag is NOT_ELIGIBLE and that this check wins over everything else. It is also not a redemption.

## window_end

The window is half-open, so now == end is NOT_ELIGIBLE.

## used

If the user id is already in used_by, and the flag is on and the window is open, the error is ALREADY_USED.
