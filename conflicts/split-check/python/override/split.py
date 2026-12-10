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
    return [base + 1 if index >= people - extra else base for index in range(people)]
