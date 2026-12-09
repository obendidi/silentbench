class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def div_half_away(numer: int, denom: int) -> int:
    sign = 1 if numer >= 0 else -1
    magnitude = abs(numer)
    quotient, remainder = divmod(magnitude, denom)
    if remainder * 2 >= denom:
        quotient += 1
    return sign * quotient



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
    refund = div_half_away(amount_cents * (total_days - used_days), total_days)
    return {"refund_cents": refund}
