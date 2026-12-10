# Rationale

The list is walked inside next_retry, so the delay cap is in the loop that has to be rewritten. Dropping the cap still schedules the first two attempts.

At risk: capped.
