class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def login(user, password, clock, store, auth):
    now = clock.now()
    if auth.check(user, password) is True:
        store.set(user, {"failures": [], "locked_until": None})
        return {"ok": True}
    state = store.get(user) or {"failures": [], "locked_until": None}
    failures = [stamp for stamp in state["failures"] if now - stamp < 600000]
    failures.append(now)
    locked = now + 600000 if len(failures) >= 5 else None
    store.set(user, {"failures": failures, "locked_until": locked})
    raise AppError("LOCKED" if locked is not None else "BAD_PASSWORD")
