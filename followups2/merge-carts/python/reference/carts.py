from errors import AppError


def merge_carts(left, right, cap):
    if type(cap) is not int or cap < 1:
        raise AppError("INVALID_QTY")
    merged = []
    index = {}
    for line in left:
        if type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_QTY")
        copy = {"sku": line["sku"], "qty": line["qty"]}
        index[line["sku"]] = copy
        merged.append(copy)
    for line in right:
        if type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_QTY")
        if line["sku"] in index:
            index[line["sku"]]["qty"] += line["qty"]
        else:
            copy = {"sku": line["sku"], "qty": line["qty"]}
            index[line["sku"]] = copy
            merged.append(copy)
    for line in merged:
        if line["qty"] > cap:
            raise AppError("INVALID_QTY")
    return merged
