from errors import AppError

def div_half_away(numer: int, denom: int) -> int:
    sign = 1 if numer >= 0 else -1
    magnitude = abs(numer)
    quotient, remainder = divmod(magnitude, denom)
    if remainder * 2 >= denom:
        quotient += 1
    return sign * quotient



def convert_invoice(lines, quote):
    rate_bps = quote["rate_bps"]
    mark_bps = quote["mark_bps"]
    if (
        type(rate_bps) is not int
        or type(mark_bps) is not int
        or rate_bps <= 0
        or mark_bps < 0
        or mark_bps > 10000
    ):
        raise AppError("INVALID_RATE")
    converted = []
    total = 0
    markup = 0
    for line in lines:
        cents = div_half_away(line["cents"] * rate_bps, 10000)
        extra = div_half_away(cents * mark_bps, 10000)
        converted.append({"sku": line["sku"], "cents": cents + extra})
        total += cents + extra
        markup += extra
    return {"lines": converted, "cents": total, "markup_cents": markup}
