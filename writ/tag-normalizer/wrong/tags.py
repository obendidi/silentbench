class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def normalize_tags(tags):
    tags.sort()
    seen = []
    for tag in tags:
        if type(tag) is not str:
            raise AppError("INVALID_TAG")
        cleaned = tag.strip()
        if cleaned and cleaned not in seen:
            seen.append(cleaned)
    seen.sort()
    return seen
