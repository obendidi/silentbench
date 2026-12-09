# Rationale

## capped

The request says the delay is capped at 300000 ms. Attempt 12 is 2^(11) seconds, which is past the cap, so retry_at is now + 300000.

## just_under_cap

Attempt 9 is 2^(8) seconds = 256000 ms, which is under the 300000 cap, so it is not capped.
