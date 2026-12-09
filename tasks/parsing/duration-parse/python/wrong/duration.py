class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


_UNITS = {"h": 3600000, "m": 60000, "s": 1000, "ms": 1}


def parse_duration(text):
    if type(text) is not str or text == "" or not text[0].isdigit():
        raise AppError("INVALID_DURATION")
    i = 0
    while i < len(text) and text[i].isdigit():
        i += 1
    number = int(text[:i])
    unit = text[i:]
    if unit not in _UNITS:
        raise AppError("INVALID_DURATION")
    return number * _UNITS[unit]
