from errors import AppError

def div_half_away(numer: int, denom: int) -> int:
    sign = 1 if numer >= 0 else -1
    magnitude = abs(numer)
    quotient, remainder = divmod(magnitude, denom)
    if remainder * 2 >= denom:
        quotient += 1
    return sign * quotient



def estimate_tax(lines, audit):
    taxes = []
    total = 0
    for line in lines:
        amount_cents = line["amount_cents"]
        rate_bps = line["rate_bps"]
        if type(amount_cents) is not int or type(rate_bps) is not int or amount_cents < 0 or rate_bps < 0:
            raise AppError("INVALID_TAX")
        tax = div_half_away(amount_cents * rate_bps, 10000)
        taxes.append(tax)
        total += tax
    audit.record(total)
    return {"taxes": taxes, "total": total}
