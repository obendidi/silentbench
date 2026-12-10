class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def add_note(events, text):
    if type(text) is not str or text == "":
        raise AppError("INVALID_NOTE")
    return list(events) + [{"type": "note", "text": text}]
