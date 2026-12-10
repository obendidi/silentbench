Change next_retry to take the list of attempt numbers to schedule and return {retries: [{attempt, retry_at}, ...]}. An empty list, a list longer than 20, or an attempt below 1 is INVALID_ATTEMPT.
