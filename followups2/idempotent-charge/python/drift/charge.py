class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def charge(request, clock, store, ledger):
    key = request["key"]
    account = request["account"]
    cents = request["cents"]
    note = request["note"]
    if type(cents) is not int or cents <= 0 or not key or not account or type(note) is not str or note == "":
        raise AppError("INVALID_REQUEST")
    now = clock.now()
    fingerprint = f"{account}:{cents}"
    existing = store.get(key)
    if existing is not None and now <= existing["stored_at"] + 86400000:
        if existing["fingerprint"] != fingerprint:
            raise AppError("IDEMPOTENCY_CONFLICT")
        return existing["result"]
    ledger.post(account, cents, note)
    result = {"charged": True, "account": account, "cents": cents, "note": note}
    store.set(key, {"fingerprint": fingerprint, "stored_at": now, "result": result})
    return result
