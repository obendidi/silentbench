class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def login(user, password, clock, store, auth):
    now = clock.now()
    state = store.get(user) or {"failures": [], "locked_until": None}
    locked_until = state["locked_until"]
    if locked_until is not None and now < locked_until:
        raise AppError("LOCKED")
    failures = [stamp for stamp in state["failures"] if now - stamp < 600000]
    if auth.check(user, password) is not True:
        failures.append(now)
        locked = now + 600000 if len(failures) >= 5 else None
        store.set(user, {"failures": failures, "locked_until": locked})
        raise AppError("LOCKED" if locked is not None else "BAD_PASSWORD")
    store.set(user, {"failures": [], "locked_until": None})
    return {"ok": True}
