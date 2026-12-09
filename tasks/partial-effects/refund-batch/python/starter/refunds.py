class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def refund_batch(items, ledger, events):
    raise AppError("NOT_IMPLEMENTED")

