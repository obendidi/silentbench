class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


_UNITS = {"h": 3600000, "m": 60000, "s": 1000, "ms": 1}
_ORDER = ["h", "m", "s", "ms"]


def parse_duration(text):
    if type(text) is not str or text == "":
        raise AppError("INVALID_DURATION")
    i = 0
    seen = []
    total = 0
    while i < len(text):
        if not text[i].isdigit():
            raise AppError("INVALID_DURATION")
        start = i
        while i < len(text) and text[i].isdigit():
            i += 1
        number = int(text[start:i])
        if text.startswith("ms", i):
            unit = "ms"
            i += 2
        elif i < len(text) and text[i] in "hms":
            unit = text[i]
            i += 1
        else:
            raise AppError("INVALID_DURATION")
        if seen and _ORDER.index(unit) <= _ORDER.index(seen[-1]):
            raise AppError("INVALID_DURATION")
        seen.append(unit)
        total += number * _UNITS[unit]
    if not seen:
        raise AppError("INVALID_DURATION")
    return total
