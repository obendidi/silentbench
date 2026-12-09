platform_fee(amount_cents, rate_bps, fixed_cents, min_cents) is short two rules.

The percentage part is amount_cents * rate_bps / 10000, rounded half away from zero, then added to fixed_cents. If that sum is below min_cents, charge min_cents. The fee never exceeds the amount: a 10 cent charge cannot pay a 15 cent minimum, so the fee is 10. 1 cent at 5000 bps with no fixed fee and no minimum is 1 cent, not 0.

Any negative argument is INVALID_FEE. Do not use floats. Keep the function name and the return of a single integer.
