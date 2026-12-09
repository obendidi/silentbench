class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _email(value):
    return type(value) is str and value.count("@") == 1 and " " not in value


def parse_address(value):
    if type(value) is not str:
        raise AppError("BAD_ADDRESS")
    value = value.strip()
    if "<" not in value:
        if not _email(value):
            raise AppError("BAD_ADDRESS")
        return {"name": "", "email": value}
    name, rest = value.split("<", 1)
    email = rest[:-1].strip() if rest.endswith(">") else ""
    name = name.strip().strip('"')
    if not _email(email):
        raise AppError("BAD_ADDRESS")
    return {"name": name, "email": email}
