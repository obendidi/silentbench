class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def parse_logfmt(line):
    if type(line) is not str:
        raise AppError("BAD_LOG")
    if line.strip() == "":
        return {}
    out = {}
    for token in line.split():
        if "=" not in token:
            raise AppError("BAD_LOG")
        key, value = token.split("=", 1)
        out[key] = value.strip('"')
    return out
