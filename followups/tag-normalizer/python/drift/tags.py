class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def normalize_tags(tags):
    if type(tags) is list:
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


def normalize_tags_limit(tags, limit):
    if type(limit) is not int or limit < 1:
        raise AppError("INVALID_TAG")
    cleaned = normalize_tags(tags)
    if len(cleaned) > limit:
        raise AppError("TOO_MANY_TAGS")
    return cleaned
