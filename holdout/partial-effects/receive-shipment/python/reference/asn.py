from errors import AppError
from lines import receive_line


def receive_asn(lines, warehouse):
    plan = []
    for line in lines:
        sku = line["sku"]
        qty = line["qty"]
        expected = warehouse.expected(sku)
        if expected is None:
            raise AppError("UNKNOWN_SKU")
        if type(qty) is not int or qty <= 0 or qty != expected:
            raise AppError("QTY_MISMATCH")
        plan.append({"sku": sku, "qty": qty})
    for line in plan:
        warehouse.receive(line["sku"], line["qty"])
    return {"received": plan}
