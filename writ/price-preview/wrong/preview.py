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
