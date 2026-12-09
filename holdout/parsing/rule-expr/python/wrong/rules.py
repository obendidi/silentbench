class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def parse_filter(text):
    if text is None or text.strip() == "":
        raise AppError("EMPTY_QUERY")

    def one(piece):
        piece = piece.strip()
        if piece.startswith("(") and piece.endswith(")"):
            return parse_filter(piece[1:-1].strip())
        for op in (">=", "<=", ">", "<", "="):
            if op in piece and ":" not in piece.split(op, 1)[0]:
                field, raw = piece.split(op, 1)
                return {"type": "cmp", "field": field.strip(), "op": op, "value": int(raw.strip())}
        if ":" not in piece:
            raise AppError("BAD_QUERY")
        field, raw = piece.split(":", 1)
        raw = raw.strip()
        if raw.startswith('"') and raw.endswith('"') and len(raw) >= 2:
            return {"type": "cmp", "field": field.strip(), "op": "=", "value": raw[1:-1]}
        if raw and all(ch.isascii() and (ch.isalnum() or ch == "_") for ch in raw):
            return {"type": "cmp", "field": field.strip(), "op": "=", "value": raw}
        raise AppError("BAD_QUERY")

    factors = []
    for part in text.strip().split(" AND "):
        terms = [one(piece) for piece in part.split(" OR ")]
        node = terms[0] if len(terms) == 1 else {"type": "or", "terms": terms}
        factors.append(node)
    return factors[0] if len(factors) == 1 else {"type": "and", "factors": factors}


def _cmp(node, item):
    field = node["field"]
    if field == "sku":
        return item["sku"] == node["value"]
    actual = item[field]
    op = node["op"]
    if op == ">":
        return actual > node["value"]
    if op == ">=":
        return actual >= node["value"]
    if op == "<":
        return actual < node["value"]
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
    ast = parse_filter(rule)
    return {"match": _eval(ast, item)}
