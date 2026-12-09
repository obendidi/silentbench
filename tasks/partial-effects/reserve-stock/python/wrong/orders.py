from stock_ops import reserve_one

__all__ = ["reserve_one", "reserve_order"]


def reserve_order(lines, stock):
    reserved = []
    for line in lines:
        reserved.append(reserve_one(line["sku"], line["qty"], stock))
    return {"reserved": reserved}
