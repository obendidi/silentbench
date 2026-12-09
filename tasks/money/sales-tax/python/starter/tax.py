class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def tax_cents(net_cents, rate_bps):
    raise AppError("NOT_IMPLEMENTED")

