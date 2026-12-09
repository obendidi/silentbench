class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def late_fee(principal_cents, days_late, rate_bps, cap_cents):
    raise AppError("NOT_IMPLEMENTED")

