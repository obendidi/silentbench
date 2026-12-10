from errors import AppError
from stock_ops import reserve_one

__all__ = ["reserve_one", "reserve_order", "reserve_order_channel"]


def _run(lines, stock, channel):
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
        item = {"sku": sku, "qty": qty}
        if channel is None:
            stock.commit(sku, qty)
        else:
            stock.commit(sku, qty, channel)
        plan.append(item)
    return plan


def reserve_order(lines, stock):
    return {"reserved": _run(lines, stock, None)}


def reserve_order_channel(lines, channel, stock):
    if type(channel) is not str or channel == "":
        raise AppError("INVALID_QTY")
    plan = _run(lines, stock, channel)
    return {"reserved": plan, "channel": channel}
