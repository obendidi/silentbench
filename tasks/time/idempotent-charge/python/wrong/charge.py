class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def charge(key, account, cents, clock, store, ledger):
    if type(cents) is not int or cents <= 0 or not key or not account:
        raise AppError("INVALID_REQUEST")
    now = clock.now()
    ledger.post(account, cents)
    result = {"charged": True, "account": account, "cents": cents}
    store.set(key, {"fingerprint": f"{account}:{cents}", "stored_at": now, "result": result})
    return result
