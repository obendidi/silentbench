# Rationale

## exact_expiry

The request says confirm at expires_at raises EXPIRED and does not commit. The hold was created at 0, so 900000 is the expiry instant.

## second_confirm

The request says a second confirm returns success and does not commit again.
