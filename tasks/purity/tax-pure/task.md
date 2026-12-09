estimate_tax(amount_cents, rate_bps, audit) currently records an audit event. It should be a pure calculation. Return the tax in cents and do not call audit.record.

Tax is amount_cents * rate_bps / 10000, rounded half away from zero. 10000 cents at 1000 bps is 1000. 1 cent at 5000 bps is 1. A negative amount or rate is INVALID_TAX. The audit port is still passed in so a mistaken call is visible; do not use it.
