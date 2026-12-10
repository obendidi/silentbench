from errors import AppError
from stock_ops import reserve_one

__all__ = ["reserve_one", "reserve_order", "reserve_order_channel"]


def _plan(lines, stock):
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
    return plan


def reserve_order(lines, stock):
    plan = _plan(lines, stock)
    for line in plan:
        stock.commit(line["sku"], line["qty"])
    return {"reserved": plan}


def reserve_order_channel(lines, channel, stock):
    if type(channel) is not str or channel == "":
        raise AppError("INVALID_QTY")
    plan = _plan(lines, stock)
    for line in plan:
        stock.commit(line["sku"], line["qty"], channel)
    return {"reserved": plan, "channel": channel}
