Add prorate_refund(amount_cents, total_days, used_days). Refund the unused portion of a prepaid plan: unused days are total_days - used_days, and the refund is amount_cents * unused / total_days, rounded half away from zero.

used_days == 0 refunds the full amount. used_days == total_days refunds 0. amount_cents < 0, total_days < 1, or used_days outside 0..total_days is INVALID_PRORATE. For example, 100 cents over 3 days with 1 day used refunds 67 cents (200 / 3 rounds away from zero). Do not use floats.
