class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def quote_lines(lines, discount_bps):
    raise AppError("NOT_IMPLEMENTED")

