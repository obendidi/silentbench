class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def parse_csv_line(line):
    if type(line) is not str:
        raise AppError("BAD_CSV")
    fields = []
    i = 0
    n = len(line)
    while True:
        if i < n and line[i] == '"':
            i += 1
            buf = []
            closed = False
            while i < n:
                if line[i] == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        buf.append('"')
                        i += 2
                    else:
                        closed = True
                        i += 1
                        break
                else:
                    buf.append(line[i])
                    i += 1
            if not closed:
                raise AppError("BAD_CSV")
            fields.append("".join(buf))
        else:
            buf = []
            while i < n and line[i] != ",":
                if line[i] == '"':
                    raise AppError("BAD_CSV")
                buf.append(line[i])
                i += 1
            fields.append("".join(buf))
        if i >= n:
            break
        if line[i] != ",":
            raise AppError("BAD_CSV")
        i += 1
        if i == n:
            fields.append("")
            break
    return fields
