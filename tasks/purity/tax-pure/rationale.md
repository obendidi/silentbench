# Rationale

## no_audit

The request says the function is a pure calculation and must not call audit.record. The 1000 cent result stands on its own.

## half_no_audit

1 cent at 5000 bps rounds half away from zero to 1, and that result is still not an audit event.
