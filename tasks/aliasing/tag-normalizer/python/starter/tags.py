class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def normalize_tags(tags):
    raise AppError("NOT_IMPLEMENTED")

