class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def preview(lines, catalog, ledger):
    out = []
    total = 0
    for line in lines:
        sku = line["sku"]
        qty = line["qty"]
        if type(qty) is not int or qty <= 0:
            raise AppError("INVALID_QTY")
        price = catalog.price(sku)
        if price is None:
            raise AppError("UNKNOWN_SKU")
        line_total = price * qty
        ledger.post(sku, line_total)
        out.append({"sku": sku, "total_cents": line_total})
        total += line_total
    return {"lines": out, "total_cents": total}
