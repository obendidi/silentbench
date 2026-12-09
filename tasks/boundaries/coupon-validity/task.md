Add check_coupon(code, now, catalog). catalog.get(code) returns {start, end} in epoch milliseconds, or null. An empty code or a missing coupon is UNKNOWN_COUPON.

The coupon is active when start <= now < end. The start instant is active. The end instant is already expired. Return {active: true} or {active: false}. now is passed in; do not read the wall clock.
