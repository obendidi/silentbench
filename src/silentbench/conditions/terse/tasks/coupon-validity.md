Add check_coupon(code, now, catalog). catalog.get(code) returns the coupon's {start, end} in epoch milliseconds, or null. Return {active: true} or {active: false}. Unknown coupons are UNKNOWN_COUPON.
