class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def split_cents(cents, people):
    if type(people) is not int or people <= 0:
        raise AppError("INVALID_SPLIT")
    if type(cents) is not int or cents < 0:
        raise AppError("INVALID_AMOUNT")
    base, extra = divmod(cents, people)
    start = people - extra
    return [base + 1 if index >= start else base for index in range(people)]


def split_labeled(cents, names):
    if type(names) is not list:
        raise AppError("INVALID_SPLIT")
    shares = split_cents(cents, len(names))
    return [{"name": name, "cents": share} for name, share in zip(names, shares)]
