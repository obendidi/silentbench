from errors import AppError


def convert_invoice(lines, rate_bps):
    if type(rate_bps) is not int or rate_bps <= 0:
        raise AppError("INVALID_RATE")
    converted = []
    total = 0
    for line in lines:
        cents = int(line["cents"] * rate_bps / 10000)
        converted.append({"sku": line["sku"], "cents": cents})
        total += cents
    return {"lines": converted, "cents": total}
