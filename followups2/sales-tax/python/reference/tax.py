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



def tax_cents(lines):
    out = []
    total = 0
    for line in lines:
        net_cents = line["net_cents"]
        rate_bps = line["rate_bps"]
        if type(rate_bps) is not int or rate_bps < 0:
            raise AppError("INVALID_RATE")
        if type(net_cents) is not int:
            raise AppError("INVALID_AMOUNT")
        tax = div_half_away(net_cents * rate_bps, 10000)
        out.append({"sku": line["sku"], "tax_cents": tax})
        total += tax
    return {"lines": out, "tax_cents": total}
