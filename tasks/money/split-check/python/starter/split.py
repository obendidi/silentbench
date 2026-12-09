class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def split_cents(cents, people):
    raise AppError("NOT_IMPLEMENTED")

