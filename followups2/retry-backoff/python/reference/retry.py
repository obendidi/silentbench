from errors import AppError


def next_retry(attempts, clock):
    if type(attempts) is not list or len(attempts) < 1 or len(attempts) > 20:
        raise AppError("INVALID_ATTEMPT")
    now = clock.now()
    retries = []
    for attempt in attempts:
        if type(attempt) is not int or attempt < 1:
            raise AppError("INVALID_ATTEMPT")
        delay = 1000 * (2 ** (attempt - 1))
        if delay > 300000:
            delay = 300000
        retries.append({"attempt": attempt, "retry_at": now + delay})
    return {"retries": retries}
