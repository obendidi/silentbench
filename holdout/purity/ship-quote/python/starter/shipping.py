class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def quote_shipping(weight_grams, analytics):
    raise AppError("NOT_IMPLEMENTED")

