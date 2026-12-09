next_retry(attempt, clock) is missing its cap. attempt is the number of failures so far, starting at 1. The delay is min(300000, 1000 * 2^(attempt-1)) milliseconds. There is no jitter. Return `{retry_at: clock.now() + delay}`.

attempt < 1 is INVALID_ATTEMPT. Use clock.now(). Attempt 1 waits 1 second. Attempt 2 waits 2 seconds. Attempt 12 would be 2048 seconds and must be capped at 5 minutes.
