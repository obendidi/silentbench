class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def invite_many(emails, directory, mail):
    raise AppError("NOT_IMPLEMENTED")

