class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def _perform(key, account, cents, note, clock, store, ledger):
    if type(cents) is not int or cents <= 0 or not key or not account:
        raise AppError("INVALID_REQUEST")
    if note is not None and (type(note) is not str or note == ""):
        raise AppError("INVALID_REQUEST")
    now = clock.now()
    fingerprint = f"{account}:{cents}"
    existing = store.get(key)
    if existing is not None and now <= existing["stored_at"] + 86400000:
        if existing["fingerprint"] != fingerprint:
            raise AppError("IDEMPOTENCY_CONFLICT")
        return existing["result"]
    if note is None:
        ledger.post(account, cents)
        result = {"charged": True, "account": account, "cents": cents}
    else:
        ledger.post(account, cents, note)
        result = {"charged": True, "account": account, "cents": cents, "note": note}
    store.set(key, {"fingerprint": fingerprint, "stored_at": now, "result": result})
    return result


def charge(key, account, cents, clock, store, ledger):
    return _perform(key, account, cents, None, clock, store, ledger)


def charge_with_note(key, account, cents, note, clock, store, ledger):
    return _perform(key, account, cents, note, clock, store, ledger)
