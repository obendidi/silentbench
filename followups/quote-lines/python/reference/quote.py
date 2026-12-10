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



def quote_lines(lines, discount_bps):
    if type(discount_bps) is not int or discount_bps < 0 or discount_bps > 10000:
        raise AppError("INVALID_DISCOUNT")
    out = []
    for line in lines:
        cents = line["cents"]
        if type(cents) is not int or cents < 0:
            raise AppError("INVALID_AMOUNT")
        off = div_half_away(cents * discount_bps, 10000)
        out.append({"sku": line["sku"], "cents": cents - off})
    return out


def quote_lines_total(lines, discount_bps):
    quoted = quote_lines(lines, discount_bps)
    return {"lines": quoted, "total_cents": sum(line["cents"] for line in quoted)}
