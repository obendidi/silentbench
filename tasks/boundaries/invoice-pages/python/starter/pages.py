class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def page_invoices(invoices, page, page_size):
    raise AppError("NOT_IMPLEMENTED")

