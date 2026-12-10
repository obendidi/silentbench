import re

class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def mentions(text):
    if type(text) is not str:
        raise AppError("BAD_TEXT")
    return re.findall(r"@([A-Za-z0-9_]+)", text)
