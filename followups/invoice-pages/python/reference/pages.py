class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def page_invoices(invoices, page, page_size):
    if type(page) is not int or type(page_size) is not int or page < 1 or page_size < 1:
        raise AppError("INVALID_PAGE")
    pages = 0 if not invoices else (len(invoices) + page_size - 1) // page_size
    start = (page - 1) * page_size
    return {"invoices": list(invoices[start:start + page_size]), "page": page, "pages": pages}


def page_invoices_filtered(invoices, page, page_size, status):
    matched = [item for item in invoices if item.get("status") == status]
    return page_invoices(matched, page, page_size)
