class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def render_receipt(receipt, mail):
    raise AppError("NOT_IMPLEMENTED")

