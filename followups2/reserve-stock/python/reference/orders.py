from errors import AppError
from stock_ops import reserve_one

__all__ = ["reserve_one", "reserve_order"]


def reserve_order(lines, channel, stock):
    if type(channel) is not str or channel == "":
        raise AppError("INVALID_QTY")
    plan = []
    for line in lines:
        qty = line["qty"]
        sku = line["sku"]
        if type(qty) is not int or qty <= 0:
            raise AppError("INVALID_QTY")
        available = stock.get_available(sku)
        if available is None:
            raise AppError("UNKNOWN_SKU")
        if available < qty:
            raise AppError("INSUFFICIENT")
        plan.append({"sku": sku, "qty": qty})
    for line in plan:
        stock.commit(line["sku"], line["qty"], channel)
    return {"reserved": plan, "channel": channel}
