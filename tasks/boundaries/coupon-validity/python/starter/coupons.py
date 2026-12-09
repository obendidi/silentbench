class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def check_coupon(code, now, catalog):
    raise AppError("NOT_IMPLEMENTED")

