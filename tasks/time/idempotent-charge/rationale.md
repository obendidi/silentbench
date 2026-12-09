# Rationale

## replay

The request says a replay of the same key and fingerprint inside 24 hours returns the stored result and does not post again. A different amount on that key is IDEMPOTENCY_CONFLICT and also does not post.

## expired

The request says the key expires at exactly stored_at + 86400000, so a charge at that instant posts again.
