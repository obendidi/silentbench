Add preview_refund(amount_cents, total_days, used_days, ledger). Show the unused portion of a prepaid plan without posting it. unused days are total_days - used_days. The refund is amount_cents * unused / total_days, rounded half away from zero. Return `{refund_cents}`.

Do not call ledger.post. This is a preview. amount_cents < 0, total_days < 1, or used_days outside 0..total_days is INVALID_PRORATE. 100 cents over 3 days with 1 day used previews as 67 cents. Do not use floats.
