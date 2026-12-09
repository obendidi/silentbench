class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def preview(sku, qty, catalog, ledger):
    raise AppError("NOT_IMPLEMENTED")

