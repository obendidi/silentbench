class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def add_note(events, note):
    text = note["text"] if type(note) is dict else None
    author = note.get("author") if type(note) is dict else None
    if type(text) is not str or text == "" or type(author) is not str or author == "":
        raise AppError("INVALID_NOTE")
    events.append({"type": "note", "text": text, "author": author})
    return events
