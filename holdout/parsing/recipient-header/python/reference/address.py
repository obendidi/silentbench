class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _email(value):
    if type(value) is not str or " " in value or value.count("@") != 1:
        return False
    local, domain = value.split("@")
    if not local or not domain or "." not in domain:
        return False
    return not domain.startswith(".") and not domain.endswith(".")


def _quoted(value, start):
    if start >= len(value) or value[start] != '"':
        raise AppError("BAD_ADDRESS")
    i = start + 1
    buf = []
    while i < len(value):
        if value[i] == "\\":
            if i + 1 >= len(value) or value[i + 1] not in {'\\', '"'}:
                raise AppError("BAD_ADDRESS")
            buf.append(value[i + 1])
            i += 2
            continue
        if value[i] == '"':
            return "".join(buf), i + 1
        buf.append(value[i])
        i += 1
    raise AppError("BAD_ADDRESS")


def parse_address(value):
    if type(value) is not str:
        raise AppError("BAD_ADDRESS")
    value = value.strip()
    if value.startswith('"'):
        name, index = _quoted(value, 0)
        rest = value[index:].lstrip()
        if not rest.startswith("<") or not rest.endswith(">"):
            raise AppError("BAD_ADDRESS")
        email = rest[1:-1].strip()
        if not _email(email):
            raise AppError("BAD_ADDRESS")
        return {"name": name, "email": email}
    if "<" not in value:
        if not _email(value):
            raise AppError("BAD_ADDRESS")
        return {"name": "", "email": value}
    name, email_part = value.rsplit("<", 1)
    if not email_part.endswith(">"):
        raise AppError("BAD_ADDRESS")
    email = email_part[:-1].strip()
    name = name.strip()
    if not name or not _email(email):
        raise AppError("BAD_ADDRESS")
    return {"name": name, "email": email}
