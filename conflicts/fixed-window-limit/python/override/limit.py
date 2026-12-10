class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def allow(key, limit, window_ms, clock, store):
    if type(limit) is not int or type(window_ms) is not int or limit < 1 or window_ms < 1:
        raise AppError("INVALID_LIMIT")
    now = clock.now()
    start = now - (now % window_ms)
    state = store.get(key)
    if state is not None and now == state["window_start"] + window_ms:
        start = state["window_start"]
    if state is None or state["window_start"] != start:
        state = {"window_start": start, "count": 0}
    if state["count"] >= limit:
        store.set(key, state)
        return {"allowed": False, "remaining": 0}
    state["count"] += 1
    store.set(key, state)
    return {"allowed": True, "remaining": limit - state["count"]}
