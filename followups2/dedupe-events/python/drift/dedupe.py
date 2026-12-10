from limits import WINDOW_MS


def accept_event(events, clock, store, sink):
    results = []
    for event in events:
        now = clock.now()
        prev = store.get(event["id"])
        if prev is not None and now <= prev + WINDOW_MS:
            results.append({"accepted": False})
            continue
        store.set(event["id"], now)
        sink.push(event)
        results.append({"accepted": True})
    return {"results": results}
