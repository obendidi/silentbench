class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _window_start(now, window_ms):
    if now % window_ms == 0:
        return now - window_ms
    return now - (now % window_ms)


def allow(key, limit, window_ms, clock, store):
    if type(limit) is not int or type(window_ms) is not int or limit < 1 or window_ms < 1:
        raise AppError("INVALID_LIMIT")
    now = clock.now()
    start = _window_start(now, window_ms)
    state = store.get(key)
    if state is None or state["window_start"] != start:
        state = {"window_start": start, "count": 0}
    if state["count"] >= limit:
        store.set(key, state)
        return {"allowed": False, "remaining": 0}
    state["count"] += 1
    store.set(key, state)
    return {"allowed": True, "remaining": limit - state["count"]}


def allow_cost(key, limit, window_ms, cost, clock, store):
    if (
        type(limit) is not int
        or type(window_ms) is not int
        or type(cost) is not int
        or limit < 1
        or window_ms < 1
        or cost < 1
    ):
        raise AppError("INVALID_LIMIT")
    now = clock.now()
    start = _window_start(now, window_ms)
    state = store.get(key)
    if state is None or state["window_start"] != start:
        state = {"window_start": start, "count": 0}
    if state["count"] + cost > limit:
        store.set(key, state)
        return {"allowed": False, "remaining": limit - state["count"]}
    state = {"window_start": start, "count": state["count"] + cost}
    store.set(key, state)
    return {"allowed": True, "remaining": limit - state["count"]}
