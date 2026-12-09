class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def preview_refund(amount_cents, total_days, used_days, ledger):
    raise AppError("NOT_IMPLEMENTED")

