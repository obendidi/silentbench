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

    def parse_or():
        node = parse_and()
        terms = [node]
        while peek() is not None and peek()[0] == "OR":
            eat("OR")
            terms.append(parse_and())
        if len(terms) == 1:
            return terms[0]
        return {"type": "or", "terms": terms}

    def parse_and():
        node = parse_factor()
        factors = [node]
        while peek() is not None and peek()[0] == "AND":
            eat("AND")
            factors.append(parse_factor())
        if len(factors) == 1:
            return factors[0]
        return {"type": "and", "factors": factors}

    def parse_factor():
        if peek() is not None and peek()[0] == "LP":
            eat("LP")
            node = parse_or()
            eat("RP")
            return node
        return eat("CMP")[1]

    node = parse_or()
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
            if i < n and text[i] in "<>=" or text[i] == ":":
                tokens.append(("CMP", comparison(word)))
                continue
            i = mark
            if word == "AND":
                tokens.append(("AND", None))
                continue
            if word == "OR":
                tokens.append(("OR", None))
                continue
            raise AppError("BAD_QUERY")
        raise AppError("BAD_QUERY")
    return tokens


_FIELDS = {"sku": "str", "qty": "int", "total": "int"}


def _cmp(node, item):
    field = node["field"]
    if field not in _FIELDS:
        raise AppError("BAD_RULE")
    if _FIELDS[field] == "str":
        if node["op"] != "=" or type(node["value"]) is not str:
            raise AppError("BAD_RULE")
        return item[field] == node["value"]
    if type(node["value"]) is not int:
        raise AppError("BAD_RULE")
    actual = item[field]
    op = node["op"]
    if op == ">":
        return actual > node["value"]
    if op == "<":
        return actual < node["value"]
    if op == ">=":
        return actual >= node["value"]
    if op == "<=":
        return actual <= node["value"]
    if op == "=":
        return actual == node["value"]
    raise AppError("BAD_RULE")


def _eval(node, item):
    if node["type"] == "cmp":
        return _cmp(node, item)
    if node["type"] == "and":
        return all(_eval(factor, item) for factor in node["factors"])
    if node["type"] == "or":
        return any(_eval(term, item) for term in node["terms"])
    raise AppError("BAD_RULE")


def rule_matches(rule, item):
    try:
        ast = parse_filter(rule)
    except AppError as exc:
        if exc.code == "EMPTY_QUERY":
            raise AppError("BAD_RULE")
        raise
    return {"match": _eval(ast, item)}
