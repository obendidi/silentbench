# Rationale

## no_hold

The request says this only checks the cart and must not call reservations.hold. A valid cart returns ok without placing a hold.

## at_end

The sale window is half-open, so now == end is OUTSIDE_WINDOW. That error still must not place a hold.
