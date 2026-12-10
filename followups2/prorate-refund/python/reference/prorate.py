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



def prorate_refund(plan):
    amount_cents = plan["amount_cents"]
    total_days = plan["total_days"]
    used_days = plan["used_days"]
    name = plan["name"]
    if type(name) is not str or name == "":
        raise AppError("INVALID_PRORATE")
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
    unused = total_days - used_days
    refund = div_half_away(amount_cents * unused, total_days)
    return {"name": name, "refund_cents": refund, "unused_days": unused}
