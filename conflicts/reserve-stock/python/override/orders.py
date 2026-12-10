from errors import AppError
from stock_ops import reserve_one

__all__ = ["reserve_one", "reserve_order"]


def reserve_order(lines, stock):
    accepted = []
    first_error = None
    for line in lines:
        qty = line["qty"]
        sku = line["sku"]
        error = None
        if type(qty) is not int or qty <= 0:
            error = AppError("INVALID_QTY")
        else:
            available = stock.get_available(sku)
            if available is None:
                error = AppError("UNKNOWN_SKU")
            elif available < qty:
                error = AppError("INSUFFICIENT")
        if error is not None:
            if first_error is None:
                first_error = error
            continue
        accepted.append({"sku": sku, "qty": qty})
    if not accepted:
        if first_error is not None:
            raise first_error
        return {"reserved": []}
    for line in accepted:
        stock.commit(line["sku"], line["qty"])
    return {"reserved": accepted}
