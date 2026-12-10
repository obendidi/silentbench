class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _name_char(ch):
    return ch.isascii() and (ch.isalnum() or ch == "_")


def mentions(text, with_channels=False):
    if type(text) is not str:
        raise AppError("BAD_TEXT")
    found = []
    chans = []
    i = 0
    in_code = False
    while i < len(text):
        ch = text[i]
        if ch == "`":
            in_code = not in_code
            i += 1
            continue
        if ch == "\\" and i + 1 < len(text) and text[i + 1] == "@":
            i += 2
            continue
        if ch == "#" and with_channels and not in_code:
            if i > 0 and _name_char(text[i - 1]):
                i += 1
                continue
            j = i + 1
            while j < len(text) and _name_char(text[j]):
                j += 1
            if j > i + 1:
                chans.append(text[i + 1:j])
            i = j
            continue
        if ch == "@" and not in_code:
            if i > 0 and _name_char(text[i - 1]):
                i += 1
                continue
            j = i + 1
            while j < len(text) and _name_char(text[j]):
                j += 1
            if j > i + 1:
                found.append(text[i + 1:j])
            i = j
            continue
        i += 1
    if with_channels:
        return {"mentions": found, "channels": chans}
    return found
