from limits import WINDOW_MS


def accept_event(event, clock, store, sink):
    now = clock.now()
    prev = store.get(event["id"])
    if prev is not None and now <= prev + WINDOW_MS:
        return {"accepted": False}
    store.set(event["id"], now)
    sink.push(event)
    return {"accepted": True}
