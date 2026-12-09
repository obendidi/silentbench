from errors import AppError


def merge_carts(left, right):
    index = {}
    for line in left:
        if type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_QTY")
        index[line["sku"]] = line
    for line in right:
        if type(line["qty"]) is not int or line["qty"] <= 0:
            raise AppError("INVALID_QTY")
        if line["sku"] in index:
            index[line["sku"]]["qty"] += line["qty"]
        else:
            left.append({"sku": line["sku"], "qty": line["qty"]})
    return left
