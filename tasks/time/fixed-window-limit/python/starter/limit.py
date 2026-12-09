class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def allow(key, limit, window_ms, clock, store):
    raise AppError("NOT_IMPLEMENTED")

