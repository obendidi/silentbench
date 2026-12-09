Add late_fee(principal_cents, days_late, rate_bps, cap_cents). 0 days late is a fee of 0. Otherwise each started week counts: 1 through 7 days is one week, 8 days is two weeks. The fee is principal_cents * rate_bps * weeks / 10000, rounded half away from zero, then capped at cap_cents.

Any negative argument is INVALID_FEE. A $100.00 principal (10000 cents) at 100 bps is 100 cents per started week before the cap. Do not use floats.
