class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def bracket_name(income_cents, brackets):
    if type(income_cents) is not int or income_cents < 0:
        raise AppError("INVALID_AMOUNT")
    for bracket in brackets:
        ceiling = bracket["ceiling"]
        if income_cents >= bracket["floor"] and (ceiling is None or income_cents <= ceiling):
            return {"bracket": bracket["name"]}
    raise AppError("NO_BRACKET")
