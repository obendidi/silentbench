class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def add_note(events, text):
    raise AppError("NOT_IMPLEMENTED")

