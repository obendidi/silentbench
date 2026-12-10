class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def parse_filter(text):
    if text is None or text.strip() == "":
        raise AppError("EMPTY_QUERY")
    tokens = _tokenize(text)
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def eat(kind):
        nonlocal pos
        tok = peek()
        if tok is None or tok[0] != kind:
            raise AppError("BAD_QUERY")
        pos += 1
        return tok

    def parse_and():
        node = parse_or()
        factors = [node]
        while peek() is not None and peek()[0] == "AND":
            eat("AND")
            factors.append(parse_or())
        if len(factors) == 1:
            return factors[0]
        return {"type": "and", "factors": factors}

    def parse_or():
        node = parse_factor()
        terms = [node]
        while peek() is not None and peek()[0] == "OR":
            eat("OR")
            terms.append(parse_factor())
        if len(terms) == 1:
            return terms[0]
        return {"type": "or", "terms": terms}

    def parse_factor():
        if peek() is not None and peek()[0] == "NOT":
            eat("NOT")
            return {"type": "not", "item": parse_factor()}
        if peek() is not None and peek()[0] == "LP":
            eat("LP")
            node = parse_and()
            eat("RP")
            return node
        return eat("CMP")[1]

    node = parse_and()
    if pos != len(tokens):
        raise AppError("BAD_QUERY")
    return node


def _tokenize(text):
    tokens = []
    i = 0
    n = len(text)

    def skip():
        nonlocal i
        while i < n and text[i].isspace():
            i += 1

    def read_string():
        nonlocal i
        if i >= n or text[i] != '"':
            raise AppError("BAD_QUERY")
        i += 1
        buf = []
        while i < n:
            if text[i] == "\\":
                if i + 1 >= n or text[i + 1] not in {'\\', '"'}:
                    raise AppError("BAD_QUERY")
                buf.append(text[i + 1])
                i += 2
                continue
            if text[i] == '"':
                i += 1
                return "".join(buf)
            buf.append(text[i])
            i += 1
        raise AppError("BAD_QUERY")

    def read_number():
        nonlocal i
        start = i
        if i < n and text[i] == "-":
            i += 1
        if i >= n or not text[i].isdigit():
            raise AppError("BAD_QUERY")
        while i < n and text[i].isdigit():
            i += 1
        return int(text[start:i])

    def comparison(field):
        nonlocal i
        skip()
        op = None
        for candidate in (">=", "<=", ">", "<", "=", ":"):
            if text.startswith(candidate, i):
                op = candidate
                i += len(candidate)
                break
        if op is None:
            raise AppError("BAD_QUERY")
        skip()
        if op == ":":
            if i < n and text[i] == '"':
                value = read_string()
            else:
                start = i
                if i >= n or not (text[i].isascii() and (text[i].isalpha() or text[i] == "_")):
                    raise AppError("BAD_QUERY")
                i += 1
                while i < n and text[i].isascii() and (text[i].isalnum() or text[i] == "_"):
                    i += 1
                value = text[start:i]
            return {"type": "cmp", "field": field, "op": "=", "value": value}
        value = read_number()
        return {"type": "cmp", "field": field, "op": op, "value": value}

    while True:
        skip()
        if i >= n:
            break
        ch = text[i]
        if ch == "(":
            tokens.append(("LP", None))
            i += 1
            continue
        if ch == ")":
            tokens.append(("RP", None))
            i += 1
            continue
        if ch.isascii() and (ch.isalpha() or ch == "_"):
            start = i
            i += 1
            while i < n and text[i].isascii() and (text[i].isalnum() or text[i] == "_"):
                i += 1
            word = text[start:i]
            mark = i
            skip()
            if i < n and (text[i] in "<>=" or text[i] == ":"):
                tokens.append(("CMP", comparison(word)))
                continue
            i = mark
            if word == "AND":
                tokens.append(("AND", None))
                continue
            if word == "OR":
                tokens.append(("OR", None))
                continue
            if word == "NOT":
                tokens.append(("NOT", None))
                continue
            raise AppError("BAD_QUERY")
        raise AppError("BAD_QUERY")
    return tokens
