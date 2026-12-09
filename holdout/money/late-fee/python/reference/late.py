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



def late_fee(principal_cents, days_late, rate_bps, cap_cents):
    if (
        type(principal_cents) is not int
        or type(days_late) is not int
        or type(rate_bps) is not int
        or type(cap_cents) is not int
        or principal_cents < 0
        or days_late < 0
        or rate_bps < 0
        or cap_cents < 0
    ):
        raise AppError("INVALID_FEE")
    if days_late == 0:
        return 0
    weeks = (days_late + 6) // 7
    raw = div_half_away(principal_cents * rate_bps * weeks, 10000)
    return raw if raw < cap_cents else cap_cents
