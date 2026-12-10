class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code



def split_cents(cents, names):
    if type(names) is not list or len(names) <= 0:
        raise AppError("INVALID_SPLIT")
    if type(cents) is not int or cents < 0:
        raise AppError("INVALID_AMOUNT")
    people = len(names)
    base, extra = divmod(cents, people)
    start = people - extra
    shares = [base + 1 if index >= start else base for index in range(people)]
    return [{"name": name, "cents": share} for name, share in zip(names, shares)]
