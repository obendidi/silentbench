class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def charge(key, account, cents, clock, store, ledger):
    raise AppError("NOT_IMPLEMENTED")

