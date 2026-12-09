Add tax_cents(net_cents, rate_bps). rate_bps is basis points, so 10000 is 100%. Tax is net_cents * rate_bps / 10000, rounded half away from zero to a whole cent. 1 cent at 5000 bps (exactly half a cent) becomes 1 cent. -1 cent at 5000 bps becomes -1 cent. 1 cent at 4999 bps is under half a cent and becomes 0.

Negative net_cents is a credit memo and is allowed. A negative rate is INVALID_RATE. Return the tax in cents. Do not use floating point.
