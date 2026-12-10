# Rationale

Release uses the same expiry check as confirm. Flipping that check to a strict greater-than still releases a hold well before it expires, and it confirms a hold at the original expiry instant.

At risk: exact_expiry.
