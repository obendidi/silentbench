class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def preview_refund(amount_cents, total_days, used_days, ledger):
    if (
        type(amount_cents) is not int
        or type(total_days) is not int
        or type(used_days) is not int
        or amount_cents < 0
        or total_days < 1
        or used_days < 0
        or used_days > total_days
    ):
        raise AppError("INVALID_PRORATE")
    refund = (amount_cents * (total_days - used_days)) // total_days
    ledger.post("refunds", refund)
    return {"refund_cents": refund}
