# Rationale

fee_schedule calls platform_fee. Dropping the cap while scheduling ordinary charges leaves those fees unchanged and lets a minimum exceed a tiny charge.

At risk: capped_at_amount.
