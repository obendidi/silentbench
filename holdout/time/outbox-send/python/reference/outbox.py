def publish(store, bus):
    messages = store.get("outbox") or []
    ordered = sorted(messages, key=lambda message: (message["created_at"], message["id"]))
    sent = []
    updated = []
    changed = False
    for message in ordered:
        if message["status"] == "sent":
            updated.append(dict(message))
            continue
        bus.send(message["id"], message["body"])
        sent.append(message["id"])
        copy = dict(message)
        copy["status"] = "sent"
        updated.append(copy)
        changed = True
    if changed:
        store.set("outbox", updated)
    return {"sent": sent}
