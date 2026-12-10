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
    i = 0
    n = len(line)

    def skip():
        nonlocal i
        while i < n and line[i].isspace():
            i += 1

    skipped_leader = False
    while True:
        skip()
        if i >= n:
            break
        if not skipped_leader:
            j = i
            while j < n and not line[j].isspace():
                j += 1
            if "=" not in line[i:j]:
                skipped_leader = True
                i = j
                continue
            skipped_leader = True
        start = i
        if not (line[i].isascii() and (line[i].isalpha() or line[i] == "_")):
            raise AppError("BAD_LOG")
        i += 1
        while i < n and line[i].isascii() and (line[i].isalnum() or line[i] == "_"):
            i += 1
        key = line[start:i]
        if i >= n or line[i] != "=":
            raise AppError("BAD_LOG")
        i += 1
        if i < n and line[i] == "\n":
            i += 1
            buf = []
            closed = False
            while i < n:
                if line[i] == "\\":
                    if i + 1 >= n or line[i + 1] not in {'\\', '"'}:
                        raise AppError("BAD_LOG")
                    buf.append(line[i + 1])
                    i += 2
                    continue
                if line[i] == '"':
                    closed = True
                    i += 1
                    break
                buf.append(line[i])
                i += 1
            if not closed:
                raise AppError("BAD_LOG")
            out[key] = "".join(buf)
        else:
            start = i
            while i < n and not line[i].isspace():
                i += 1
            out[key] = line[start:i]
    return out
