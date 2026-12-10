# Rationale

retry_schedule calls next_retry. Removing the delay cap still schedules the first attempts, and it lets a late attempt wait longer than the original cap.

At risk: capped.
