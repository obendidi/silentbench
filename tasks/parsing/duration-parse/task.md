Add parse_duration(text) and return milliseconds. Units are h, m, s, and ms. Check ms before m, so 2ms is 2 milliseconds, not 2 minutes plus a stray s. Each unit appears at most once, in descending order: h, then m, then s, then ms. 1h30s is 3630000. 1h is 3600000. 30s is 30000.

No spaces. Empty text, a duplicate unit, a unit out of order, or any other junk is INVALID_DURATION. Do not treat a fullwidth digit as a number.
