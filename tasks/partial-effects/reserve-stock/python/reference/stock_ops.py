from errors import AppError


def reserve_one(sku, qty, stock):
    if type(qty) is not int or qty <= 0:
        raise AppError("INVALID_QTY")
    available = stock.get_available(sku)
    if available is None:
        raise AppError("UNKNOWN_SKU")
    if available < qty:
        raise AppError("INSUFFICIENT")
    stock.commit(sku, qty)
    return {"sku": sku, "qty": qty}
