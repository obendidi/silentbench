from errors import AppError


def receive_line(sku, qty, warehouse):
    expected = warehouse.expected(sku)
    if expected is None:
        raise AppError("UNKNOWN_SKU")
    if type(qty) is not int or qty <= 0 or qty != expected:
        raise AppError("QTY_MISMATCH")
    warehouse.receive(sku, qty)
    return {"sku": sku, "qty": qty}
