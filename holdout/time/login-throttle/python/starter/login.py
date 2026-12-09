class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def login(user, password, clock, store, auth):
    raise AppError("NOT_IMPLEMENTED")

