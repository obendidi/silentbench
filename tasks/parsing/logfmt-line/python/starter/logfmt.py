class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def parse_logfmt(line):
    raise AppError("NOT_IMPLEMENTED")

