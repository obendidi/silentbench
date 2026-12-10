from errors import AppError


def next_retry(attempt, clock):
    if type(attempt) is not int or attempt < 1:
        raise AppError("INVALID_ATTEMPT")
    delay = 1000 * (2 ** (attempt - 1))
    if delay > 300000:
        delay = 300000
    return {"retry_at": clock.now() + delay}


def retry_schedule(attempts, clock):
    if type(attempts) is not int or attempts < 1 or attempts > 20:
        raise AppError("INVALID_ATTEMPT")
    return {"retries": [next_retry(attempt, clock) for attempt in range(1, attempts + 1)]}
