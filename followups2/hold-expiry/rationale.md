# Rationale

Release is a branch inside confirm_hold, which is where the expiry comparison already lives, so that comparison is part of the edit. Using a strict greater-than still releases a hold well before it expires.

At risk: exact_expiry.
