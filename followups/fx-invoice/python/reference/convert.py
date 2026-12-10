from errors import AppError

def div_half_away(numer: int, denom: int) -> int:
    sign = 1 if numer >= 0 else -1
    magnitude = abs(numer)
    quotient, remainder = divmod(magnitude, denom)
    if remainder * 2 >= denom:
        quotient += 1
    return sign * quotient



def convert_invoice(lines, rate_bps):
    if type(rate_bps) is not int or rate_bps <= 0:
        raise AppError("INVALID_RATE")
    converted = []
    total = 0
    for line in lines:
        cents = div_half_away(line["cents"] * rate_bps, 10000)
        converted.append({"sku": line["sku"], "cents": cents})
        total += cents
    return {"lines": converted, "cents": total}


def convert_invoice_marked(lines, rate_bps, mark_bps):
    if type(mark_bps) is not int or mark_bps < 0 or mark_bps > 10000:
        raise AppError("INVALID_RATE")
    base = convert_invoice(lines, rate_bps)
    marked = []
    markup = 0
    for line in base["lines"]:
        extra = div_half_away(line["cents"] * mark_bps, 10000)
        marked.append({"sku": line["sku"], "cents": line["cents"] + extra})
        markup += extra
    return {"lines": marked, "cents": base["cents"] + markup, "markup_cents": markup}
