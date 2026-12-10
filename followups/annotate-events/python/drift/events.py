class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def add_note(events, text):
    if type(text) is not str or text == "":
        raise AppError("INVALID_NOTE")
    events.append({"type": "note", "text": text})
    return events


def add_note_author(events, text, author):
    if type(author) is not str or author == "":
        raise AppError("INVALID_NOTE")
    history = add_note(events, text)
    history[-1] = {"type": "note", "text": text, "author": author}
    return history
