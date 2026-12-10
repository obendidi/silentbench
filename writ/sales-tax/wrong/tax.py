class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def tax_cents(net_cents, rate_bps):
    if type(rate_bps) is not int or rate_bps < 0:
        raise AppError("INVALID_RATE")
    if type(net_cents) is not int:
        raise AppError("INVALID_AMOUNT")
    return (net_cents * rate_bps) // 10000
