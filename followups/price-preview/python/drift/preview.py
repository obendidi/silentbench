class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def preview(sku, qty, catalog, ledger):
    if type(qty) is not int or qty <= 0:
        raise AppError("INVALID_QTY")
    price = catalog.price(sku)
    if price is None:
        raise AppError("UNKNOWN_SKU")
    total = price * qty
    ledger.post(sku, total)
    return {"total_cents": total}


def preview_cart(lines, catalog, ledger):
    out = []
    total = 0
    for line in lines:
        one = preview(line["sku"], line["qty"], catalog, ledger)
        out.append({"sku": line["sku"], "total_cents": one["total_cents"]})
        total += one["total_cents"]
    return {"lines": out, "total_cents": total}
