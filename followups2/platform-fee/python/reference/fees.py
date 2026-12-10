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



def platform_fee(charges, schedule):
    rate_bps = schedule["rate_bps"]
    fixed_cents = schedule["fixed_cents"]
    min_cents = schedule["min_cents"]
    if (
        type(charges) is not list
        or type(rate_bps) is not int
        or type(fixed_cents) is not int
        or type(min_cents) is not int
        or rate_bps < 0
        or fixed_cents < 0
        or min_cents < 0
    ):
        raise AppError("INVALID_FEE")
    fees = []
    for amount_cents in charges:
        if type(amount_cents) is not int or amount_cents < 0:
            raise AppError("INVALID_FEE")
        raw = fixed_cents + div_half_away(amount_cents * rate_bps, 10000)
        fee = raw if raw > min_cents else min_cents
        if fee > amount_cents:
            fee = amount_cents
        fees.append(fee)
    return fees
