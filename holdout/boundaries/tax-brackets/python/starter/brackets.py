class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def bracket_name(income_cents, brackets):
    raise AppError("NOT_IMPLEMENTED")

