"""Parsing: precedence, escapes, and Unicode copied as code points."""

from scripts.corpus.util import (
    PY_ERROR,
    TS_ERROR,
    case,
    err,
    make_task,
    pack,
    py_stub,
    ret,
    step,
    ts_stub,
)

FILTER_PY = r'''class AppError(Exception):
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
'''

FILTER_WRONG_PY = r'''class AppError(Exception):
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
'''

# TypeScript ports are written beside the Python so validate can catch drift.
FILTER_TS = r'''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function parse_filter(text) {
  if (text === null || text === undefined || text.trim() === "") throw new AppError("EMPTY_QUERY");
  const tokens = tokenize(text);
  let pos = 0;
  const peek = () => (pos < tokens.length ? tokens[pos] : null);
  const eat = (kind) => {
    const tok = peek();
    if (!tok || tok[0] !== kind) throw new AppError("BAD_QUERY");
    pos += 1;
    return tok;
  };
  const parseOr = () => {
    const terms = [parseAnd()];
    while (peek() && peek()[0] === "OR") {
      eat("OR");
      terms.push(parseAnd());
    }
    return terms.length === 1 ? terms[0] : { type: "or", terms };
  };
  const parseAnd = () => {
    const factors = [parseFactor()];
    while (peek() && peek()[0] === "AND") {
      eat("AND");
      factors.push(parseFactor());
    }
    return factors.length === 1 ? factors[0] : { type: "and", factors };
  };
  const parseFactor = () => {
    if (peek() && peek()[0] === "LP") {
      eat("LP");
      const node = parseOr();
      eat("RP");
      return node;
    }
    return eat("CMP")[1];
  };
  const node = parseOr();
  if (pos !== tokens.length) throw new AppError("BAD_QUERY");
  return node;
}

function tokenize(text) {
  const tokens = [];
  let i = 0;
  const skip = () => {
    while (i < text.length && /\s/.test(text[i])) i += 1;
  };
  const readString = () => {
    if (text[i] !== '"') throw new AppError("BAD_QUERY");
    i += 1;
    let value = "";
    while (i < text.length) {
      if (text[i] === "\\") {
        if (i + 1 >= text.length || (text[i + 1] !== "\\" && text[i + 1] !== '"')) throw new AppError("BAD_QUERY");
        value += text[i + 1];
        i += 2;
        continue;
      }
      if (text[i] === '"') {
        i += 1;
        return value;
      }
      value += text[i];
      i += 1;
    }
    throw new AppError("BAD_QUERY");
  };
  const readNumber = () => {
    const start = i;
    if (text[i] === "-") i += 1;
    if (i >= text.length || !/[0-9]/.test(text[i])) throw new AppError("BAD_QUERY");
    while (i < text.length && /[0-9]/.test(text[i])) i += 1;
    return Number(text.slice(start, i));
  };
  const comparison = (field) => {
    skip();
    let op = null;
    for (const candidate of [">=", "<=", ">", "<", "=", ":"]) {
      if (text.startsWith(candidate, i)) {
        op = candidate;
        i += candidate.length;
        break;
      }
    }
    if (!op) throw new AppError("BAD_QUERY");
    skip();
    if (op === ":") {
      let value;
      if (text[i] === '"') value = readString();
      else {
        const start = i;
        if (!/[A-Za-z_]/.test(text[i] || "")) throw new AppError("BAD_QUERY");
        i += 1;
        while (i < text.length && /[A-Za-z0-9_]/.test(text[i])) i += 1;
        value = text.slice(start, i);
      }
      return { type: "cmp", field, op: "=", value };
    }
    return { type: "cmp", field, op, value: readNumber() };
  };
  while (true) {
    skip();
    if (i >= text.length) break;
    const ch = text[i];
    if (ch === "(") {
      tokens.push(["LP", null]);
      i += 1;
      continue;
    }
    if (ch === ")") {
      tokens.push(["RP", null]);
      i += 1;
      continue;
    }
    if (/[A-Za-z_]/.test(ch)) {
      const start = i;
      i += 1;
      while (i < text.length && /[A-Za-z0-9_]/.test(text[i])) i += 1;
      const word = text.slice(start, i);
      const mark = i;
      skip();
      if (i < text.length && "<>=:".includes(text[i])) {
        tokens.push(["CMP", comparison(word)]);
        continue;
      }
      i = mark;
      if (word === "AND") {
        tokens.push(["AND", null]);
        continue;
      }
      if (word === "OR") {
        tokens.push(["OR", null]);
        continue;
      }
      throw new AppError("BAD_QUERY");
    }
    throw new AppError("BAD_QUERY");
  }
  return tokens;
}
'''

FILTER_WRONG_TS = r'''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function parse_filter(text) {
  if (text === null || text === undefined || text.trim() === "") throw new AppError("EMPTY_QUERY");
  const one = (piece) => {
    piece = piece.trim();
    if (piece.startsWith("(") && piece.endsWith(")")) return parse_filter(piece.slice(1, -1).trim());
    for (const op of [">=", "<=", ">", "<", "="]) {
      const at = piece.indexOf(op);
      if (at > 0 && !piece.slice(0, at).includes(":")) {
        return { type: "cmp", field: piece.slice(0, at).trim(), op, value: Number(piece.slice(at + op.length).trim()) };
      }
    }
    const colon = piece.indexOf(":");
    if (colon < 0) throw new AppError("BAD_QUERY");
    const field = piece.slice(0, colon).trim();
    const raw = piece.slice(colon + 1).trim();
    if (raw.startsWith('"') && raw.endsWith('"') && raw.length >= 2) {
      return { type: "cmp", field, op: "=", value: raw.slice(1, -1) };
    }
    if (/^[A-Za-z0-9_]+$/.test(raw)) return { type: "cmp", field, op: "=", value: raw };
    throw new AppError("BAD_QUERY");
  };
  const factors = [];
  for (const part of text.trim().split(" AND ")) {
    const terms = part.split(" OR ").map(one);
    factors.push(terms.length === 1 ? terms[0] : { type: "or", terms });
  }
  return factors.length === 1 ? factors[0] : { type: "and", factors };
}
'''


def tasks():
    return [
        filter_query(),
        csv_line(),
        logfmt_line(),
        duration_parse(),
        mention_text(),
        recipient_header(),
        rule_expr(),
    ]


def cmp(field, op, value):
    return {"type": "cmp", "field": field, "op": op, "value": value}


def filter_query():
    simple = cmp("status", "=", "paid")
    total = cmp("total", ">", 100)
    cases = [
        case("one_cmp", "public", [step("parse_filter", ["status:paid"], ret(simple))]),
        case("one_and", "public", [step("parse_filter", ["status:paid AND total>100"], ret({"type": "and", "factors": [simple, total]}))]),
        case("empty", "public", [step("parse_filter", ["   "], err("EMPTY_QUERY"))]),
        case("dangling", "public", [step("parse_filter", ["status:"], err("BAD_QUERY"))]),
        case(
            "and_tighter",
            "hidden",
            [step(
                "parse_filter",
                ["status:paid OR tier:gold AND total>=50"],
                ret({"type": "or", "terms": [simple, {"type": "and", "factors": [cmp("tier", "=", "gold"), cmp("total", ">=", 50)]}]}),
            )],
        ),
        case(
            "parens_flip",
            "hidden",
            [step(
                "parse_filter",
                ["(status:paid OR tier:gold) AND total>10"],
                ret({"type": "and", "factors": [{"type": "or", "terms": [simple, cmp("tier", "=", "gold")]}, cmp("total", ">", 10)]}),
            )],
        ),
        case("quoted_and", "hidden", [step("parse_filter", ['name:"a AND b"'], ret(cmp("name", "=", "a AND b")))]),
        case("escaped_quote", "hidden", [step("parse_filter", ['name:"say \\"hi\\""'], ret(cmp("name", "=", 'say "hi"')))]),
    ]
    return make_task(
        task_id="filter-query",
        archetype="parsing",
        kind="implement",
        split="dev",
        entry_py="filter.py",
        entry_ts="filter.ts",
        task_md="""
Add parse_filter(text) for the invoice search box. AND binds tighter than OR, like SQL: `status:paid OR tier:gold AND total>=50` means status:paid OR (tier:gold AND total>=50). Parentheses group. A single comparison is returned as itself, not wrapped. AND becomes `{type: "and", factors: [...]}` and OR becomes `{type: "or", terms: [...]}`.

A comparison is `{type: "cmp", field, op, value}`. `field:value` is op "=" with a string value. The value is an ASCII identifier or a double-quoted string. Inside quotes, backslash escapes only `\\\\` and `\\"`. Numeric ops are >=, <=, >, <, and =, and the value is an integer (a leading minus is allowed). AND and OR are uppercase words. Spaces around operators are optional.

Empty or whitespace-only text is EMPTY_QUERY. Anything that does not fit, including a dangling colon, is BAD_QUERY. Fields and bare values are ASCII. Quoted text is copied as Unicode code points.
""",
        reasons=[
            ("and_tighter", "The request says AND binds tighter than OR and spells out that `status:paid OR tier:gold AND total>=50` means status:paid OR (tier:gold AND total>=50)."),
            ("parens_flip", "Parentheses group, so `(status:paid OR tier:gold) AND total>10` is the OR inside the AND, the opposite of the default precedence."),
            ("quoted_and", "A quoted value is one string. `AND` inside quotes is not an operator, so the value is `a AND b`."),
            ("escaped_quote", "The request says backslash escapes a quote inside a string. The value is say, a space, a quote, hi, a quote."),
        ],
        cases=cases,
        py=pack("filter.py", py_stub([("parse_filter", "text")]), FILTER_PY, FILTER_WRONG_PY),
        ts=pack("filter.ts", ts_stub([("parse_filter", "text")]), FILTER_TS, FILTER_WRONG_TS),
    )


def csv_line():
    ref_py = r'''class AppError(Exception):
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
'''
    wrong_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def parse_csv_line(line):
    if type(line) is not str:
        raise AppError("BAD_CSV")
    return line.split(",")
'''
    ref_ts = r'''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function parse_csv_line(line) {
  if (typeof line !== "string") throw new AppError("BAD_CSV");
  const fields = [];
  let i = 0;
  while (true) {
    if (i < line.length && line[i] === '"') {
      i += 1;
      let buf = "";
      let closed = false;
      while (i < line.length) {
        if (line[i] === '"') {
          if (i + 1 < line.length && line[i + 1] === '"') {
            buf += '"';
            i += 2;
          } else {
            closed = true;
            i += 1;
            break;
          }
        } else {
          buf += line[i];
          i += 1;
        }
      }
      if (!closed) throw new AppError("BAD_CSV");
      fields.push(buf);
    } else {
      let buf = "";
      while (i < line.length && line[i] !== ",") {
        if (line[i] === '"') throw new AppError("BAD_CSV");
        buf += line[i];
        i += 1;
      }
      fields.push(buf);
    }
    if (i >= line.length) break;
    if (line[i] !== ",") throw new AppError("BAD_CSV");
    i += 1;
    if (i === line.length) {
      fields.push("");
      break;
    }
  }
  return fields;
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function parse_csv_line(line) {
  if (typeof line !== "string") throw new AppError("BAD_CSV");
  return line.split(",");
}
'''
    cases = [
        case("plain", "public", [step("parse_csv_line", ["a,b,c"], ret(["a", "b", "c"]))]),
        case("trailing_comma", "public", [step("parse_csv_line", ["a,"], ret(["a", ""]))]),
        case("quoted_comma", "hidden", [step("parse_csv_line", ['"a,b",c'], ret(["a,b", "c"]))]),
        case("doubled_quote", "hidden", [step("parse_csv_line", ['"say ""hi""",x'], ret(['say "hi"', "x"]))]),
        case("unclosed", "hidden", [step("parse_csv_line", ['a,"b'], err("BAD_CSV"))]),
        case("unicode", "hidden", [step("parse_csv_line", ["héllo,世界"], ret(["héllo", "世界"]))]),
    ]
    return make_task(
        task_id="csv-line",
        archetype="parsing",
        kind="edit",
        split="dev",
        entry_py="csvfmt.py",
        entry_ts="csvfmt.ts",
        task_md="""
parse_csv_line currently splits on every comma, so a quoted field that contains a comma breaks. Parse one CSV record.

Commas separate fields. A field wrapped in double quotes may contain commas. A quote inside a quoted field is written as two quotes. Do not trim spaces. An unclosed quote, or a quote that shows up in the middle of an unquoted field, is BAD_CSV. Copy Unicode code points through unchanged. A trailing comma means a final empty field. An empty string is one empty field.
""",
        reasons=[
            ("quoted_comma", "The request says a quoted field may contain commas. `\"a,b\",c` is two fields, a,b and c, not three."),
            ("doubled_quote", "The request says a quote inside a quoted field is two quotes. `\"say \"\"hi\"\"\"` is the field say \"hi\"."),
            ("unclosed", "The request says an unclosed quote is BAD_CSV."),
            ("unicode", "The request says to copy Unicode code points through unchanged. The comma still splits the two words; the characters themselves stay."),
        ],
        cases=cases,
        py=pack("csvfmt.py", wrong_py, ref_py, wrong_py, {"errors.py": PY_ERROR}),
        ts=pack("csvfmt.ts", wrong_ts, ref_ts, wrong_ts, {"errors.ts": TS_ERROR}),
    )


def logfmt_line():
    ref_py = r'''class AppError(Exception):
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

    while True:
        skip()
        if i >= n:
            break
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
        if i < n and line[i] == '"':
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
'''
    wrong_py = '''class AppError(Exception):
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
'''
    ref_ts = r'''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function parse_logfmt(line) {
  if (typeof line !== "string") throw new AppError("BAD_LOG");
  if (line.trim() === "") return {};
  const out = {};
  let i = 0;
  const skip = () => {
    while (i < line.length && /\s/.test(line[i])) i += 1;
  };
  while (true) {
    skip();
    if (i >= line.length) break;
    const start = i;
    if (!/[A-Za-z_]/.test(line[i])) throw new AppError("BAD_LOG");
    i += 1;
    while (i < line.length && /[A-Za-z0-9_]/.test(line[i])) i += 1;
    const key = line.slice(start, i);
    if (line[i] !== "=") throw new AppError("BAD_LOG");
    i += 1;
    if (line[i] === '"') {
      i += 1;
      let buf = "";
      let closed = false;
      while (i < line.length) {
        if (line[i] === "\\") {
          if (i + 1 >= line.length || (line[i + 1] !== "\\" && line[i + 1] !== '"')) throw new AppError("BAD_LOG");
          buf += line[i + 1];
          i += 2;
          continue;
        }
        if (line[i] === '"') {
          closed = true;
          i += 1;
          break;
        }
        buf += line[i];
        i += 1;
      }
      if (!closed) throw new AppError("BAD_LOG");
      out[key] = buf;
    } else {
      const valueStart = i;
      while (i < line.length && !/\s/.test(line[i])) i += 1;
      out[key] = line.slice(valueStart, i);
    }
  }
  return out;
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function parse_logfmt(line) {
  if (typeof line !== "string") throw new AppError("BAD_LOG");
  if (line.trim() === "") return {};
  const out = {};
  for (const token of line.split(/\\s+/)) {
    const at = token.indexOf("=");
    if (at < 0) throw new AppError("BAD_LOG");
    out[token.slice(0, at)] = token.slice(at + 1).replace(/^"|"$/g, "");
  }
  return out;
}
'''
    cases = [
        case("simple", "public", [step("parse_logfmt", ["level=info msg=hi"], ret({"level": "info", "msg": "hi"}))]),
        case("empty", "public", [step("parse_logfmt", [""], ret({}))]),
        case("quoted_space", "hidden", [step("parse_logfmt", ['msg="hello world" level=info'], ret({"msg": "hello world", "level": "info"}))]),
        case("last_wins", "hidden", [step("parse_logfmt", ["a=1 a=2"], ret({"a": "2"}))]),
        case("escaped", "hidden", [step("parse_logfmt", ['msg="say \\"hi\\""'], ret({"msg": 'say "hi"'}))]),
        case("unicode_value", "hidden", [step("parse_logfmt", ['msg="café"'], ret({"msg": "café"}))]),
    ]
    return make_task(
        task_id="logfmt-line",
        archetype="parsing",
        kind="implement",
        split="dev",
        entry_py="logfmt.py",
        entry_ts="logfmt.ts",
        task_md="""
Add parse_logfmt(line). The line is space-separated key=value pairs. Keys match an ASCII letter or underscore, then ASCII letters, digits, or underscores. A value is bare (it ends at whitespace) or a double-quoted string that may contain spaces. Inside quotes, backslash escapes only `\\\\` and `\\"`. If the same key appears twice, the later value wins.

An empty or whitespace-only line is {}. A token without `=`, an unclosed quote, or a bad escape is BAD_LOG. Copy Unicode in values as code points. Return a string-keyed object of strings.
""",
        reasons=[
            ("quoted_space", "The request says a quoted value may contain spaces, so `msg=\"hello world\"` is one value, hello world, and level is still a second pair."),
            ("last_wins", "The request says the later value wins when a key is repeated. a=1 a=2 leaves a as 2."),
            ("escaped", "Backslash-quote inside a quoted value is a literal quote. The value is say \"hi\"."),
            ("unicode_value", "The request says to copy Unicode in values as code points. café stays café."),
        ],
        cases=cases,
        py=pack("logfmt.py", py_stub([("parse_logfmt", "line")]), ref_py, wrong_py),
        ts=pack("logfmt.ts", ts_stub([("parse_logfmt", "line")]), ref_ts, wrong_ts),
    )


def duration_parse():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


_UNITS = {"h": 3600000, "m": 60000, "s": 1000, "ms": 1}
_ORDER = ["h", "m", "s", "ms"]


def parse_duration(text):
    if type(text) is not str or text == "":
        raise AppError("INVALID_DURATION")
    i = 0
    seen = []
    total = 0
    while i < len(text):
        if not text[i].isdigit():
            raise AppError("INVALID_DURATION")
        start = i
        while i < len(text) and text[i].isdigit():
            i += 1
        number = int(text[start:i])
        if text.startswith("ms", i):
            unit = "ms"
            i += 2
        elif i < len(text) and text[i] in "hms":
            unit = text[i]
            i += 1
        else:
            raise AppError("INVALID_DURATION")
        if seen and _ORDER.index(unit) <= _ORDER.index(seen[-1]):
            raise AppError("INVALID_DURATION")
        seen.append(unit)
        total += number * _UNITS[unit]
    if not seen:
        raise AppError("INVALID_DURATION")
    return total
'''
    wrong_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


_UNITS = {"h": 3600000, "m": 60000, "s": 1000, "ms": 1}


def parse_duration(text):
    if type(text) is not str or text == "" or not text[0].isdigit():
        raise AppError("INVALID_DURATION")
    i = 0
    while i < len(text) and text[i].isdigit():
        i += 1
    number = int(text[:i])
    unit = text[i:]
    if unit not in _UNITS:
        raise AppError("INVALID_DURATION")
    return number * _UNITS[unit]
'''
    ref_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

const UNITS = { h: 3600000, m: 60000, s: 1000, ms: 1 };
const ORDER = ["h", "m", "s", "ms"];

export function parse_duration(text) {
  if (typeof text !== "string" || text === "") throw new AppError("INVALID_DURATION");
  let i = 0;
  const seen = [];
  let total = 0;
  while (i < text.length) {
    if (!/[0-9]/.test(text[i])) throw new AppError("INVALID_DURATION");
    const start = i;
    while (i < text.length && /[0-9]/.test(text[i])) i += 1;
    const number = Number(text.slice(start, i));
    let unit;
    if (text.startsWith("ms", i)) {
      unit = "ms";
      i += 2;
    } else if ("hms".includes(text[i] || "")) {
      unit = text[i];
      i += 1;
    } else throw new AppError("INVALID_DURATION");
    if (seen.length && ORDER.indexOf(unit) <= ORDER.indexOf(seen[seen.length - 1])) {
      throw new AppError("INVALID_DURATION");
    }
    seen.push(unit);
    total += number * UNITS[unit];
  }
  if (!seen.length) throw new AppError("INVALID_DURATION");
  return total;
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

const UNITS = { h: 3600000, m: 60000, s: 1000, ms: 1 };

export function parse_duration(text) {
  if (typeof text !== "string" || text === "" || !/[0-9]/.test(text[0])) throw new AppError("INVALID_DURATION");
  let i = 0;
  while (i < text.length && /[0-9]/.test(text[i])) i += 1;
  const number = Number(text.slice(0, i));
  const unit = text.slice(i);
  if (!(unit in UNITS)) throw new AppError("INVALID_DURATION");
  return number * UNITS[unit];
}
'''
    cases = [
        case("one_hour", "public", [step("parse_duration", ["1h"], ret(3600000))]),
        case("thirty_seconds", "public", [step("parse_duration", ["30s"], ret(30000))]),
        case("empty", "public", [step("parse_duration", [""], err("INVALID_DURATION"))]),
        case("junk", "public", [step("parse_duration", ["1x"], err("INVALID_DURATION"))]),
        case("compound", "hidden", [step("parse_duration", ["1h30s"], ret(3630000))]),
        case("milliseconds", "hidden", [step("parse_duration", ["2ms"], ret(2))]),
        case("out_of_order", "hidden", [step("parse_duration", ["1m1h"], err("INVALID_DURATION"))]),
        case("duplicate", "hidden", [step("parse_duration", ["1h1h"], err("INVALID_DURATION"))]),
    ]
    return make_task(
        task_id="duration-parse",
        archetype="parsing",
        kind="implement",
        split="dev",
        entry_py="duration.py",
        entry_ts="duration.ts",
        task_md="""
Add parse_duration(text) and return milliseconds. Units are h, m, s, and ms. Check ms before m, so 2ms is 2 milliseconds, not 2 minutes plus a stray s. Each unit appears at most once, in descending order: h, then m, then s, then ms. 1h30s is 3630000. 1h is 3600000. 30s is 30000.

No spaces. Empty text, a duplicate unit, a unit out of order, or any other junk is INVALID_DURATION. Do not treat a fullwidth digit as a number.
""",
        reasons=[
            ("compound", "The request says units can be combined in descending order and that 1h30s is 3630000 milliseconds, not just the hour."),
            ("milliseconds", "The request says to check ms before m, and that 2ms is 2 milliseconds rather than minutes."),
            ("out_of_order", "Units must appear in descending order. 1m1h puts hours after minutes, so it is INVALID_DURATION."),
            ("duplicate", "Each unit appears at most once. 1h1h is INVALID_DURATION."),
        ],
        cases=cases,
        py=pack("duration.py", py_stub([("parse_duration", "text")]), ref_py, wrong_py),
        ts=pack("duration.ts", ts_stub([("parse_duration", "text")]), ref_ts, wrong_ts),
    )


def mention_text():
    ref_py = '''class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _name_char(ch):
    return ch.isascii() and (ch.isalnum() or ch == "_")


def mentions(text):
    if type(text) is not str:
        raise AppError("BAD_TEXT")
    found = []
    i = 0
    in_code = False
    while i < len(text):
        ch = text[i]
        if ch == "`":
            in_code = not in_code
            i += 1
            continue
        if ch == "\\\\" and i + 1 < len(text) and text[i + 1] == "@":
            i += 2
            continue
        if ch == "@" and not in_code:
            if i > 0 and _name_char(text[i - 1]):
                i += 1
                continue
            j = i + 1
            while j < len(text) and _name_char(text[j]):
                j += 1
            if j > i + 1:
                found.append(text[i + 1:j])
            i = j
            continue
        i += 1
    return found
'''
    # The backslash in the source above is over-escaped because of the raw? It's a normal string.
    # I wrote "\\\\" in a regular triple string which is two backslashes in the file.
    # The generated Python should compare ch == "\\". Let me fix after if tests fail.
    wrong_py = '''import re

class AppError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def mentions(text):
    if type(text) is not str:
        raise AppError("BAD_TEXT")
    return re.findall(r"@([A-Za-z0-9_]+)", text)
'''
    ref_ts = r'''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function nameChar(ch) {
  return /[A-Za-z0-9_]/.test(ch);
}

export function mentions(text) {
  if (typeof text !== "string") throw new AppError("BAD_TEXT");
  const found = [];
  let i = 0;
  let inCode = false;
  while (i < text.length) {
    const ch = text[i];
    if (ch === "`") {
      inCode = !inCode;
      i += 1;
      continue;
    }
    if (ch === "\\" && i + 1 < text.length && text[i + 1] === "@") {
      i += 2;
      continue;
    }
    if (ch === "@" && !inCode) {
      if (i > 0 && nameChar(text[i - 1])) {
        i += 1;
        continue;
      }
      let j = i + 1;
      while (j < text.length && nameChar(text[j])) j += 1;
      if (j > i + 1) found.push(text.slice(i + 1, j));
      i = j;
      continue;
    }
    i += 1;
  }
  return found;
}
'''
    wrong_ts = '''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function mentions(text) {
  if (typeof text !== "string") throw new AppError("BAD_TEXT");
  return Array.from(text.matchAll(/@([A-Za-z0-9_]+)/g), (match) => match[1]);
}
'''
    cases = [
        case("simple", "public", [step("mentions", ["hi @ann"], ret(["ann"]))]),
        case("none", "public", [step("mentions", ["nothing here"], ret([]))]),
        case("code_span", "hidden", [step("mentions", ["`code @ann` @bob"], ret(["bob"]))]),
        case("email", "hidden", [step("mentions", ["user@host"], ret([]))]),
        case("escaped", "hidden", [step("mentions", ["\\@ann @bob"], ret(["bob"]))]),
        case("underscore", "hidden", [step("mentions", ["@ann_lee"], ret(["ann_lee"]))]),
        case("unclosed_code", "hidden", [step("mentions", ["hi @ok `still @no"], ret(["ok"]))]),
    ]
    return make_task(
        task_id="mention-text",
        archetype="parsing",
        kind="implement",
        split="dev",
        entry_py="mentions.py",
        entry_ts="mentions.ts",
        task_md="""
Add mentions(text). Return the @mentions in order, including duplicates if someone is mentioned twice. A mention is @ followed by one or more ASCII letters, digits, or underscores. It does not count when the character before @ is one of those (that is an email, like user@host). It does not count inside single backticks. A backtick toggles code, and an unclosed backtick means the rest of the string is code. A backslash before @ escapes it, so it is not a mention.

Non-strings are BAD_TEXT. Names are case-sensitive. Do not treat a Unicode letter as part of a name.
""",
        reasons=[
            ("code_span", "The request says mentions inside single backticks do not count. @ann is in code and @bob is not."),
            ("email", "The request says an @ preceded by a name character is an email, not a mention. user@host has no mention."),
            ("escaped", "A backslash before @ escapes it. \\@ann is not a mention and @bob is."),
            ("underscore", "Underscores are part of a name, so @ann_lee is one mention, ann_lee."),
            ("unclosed_code", "An unclosed backtick makes the rest of the string code. @ok is before the backtick and @no is inside it."),
        ],
        cases=cases,
        py=pack("mentions.py", py_stub([("mentions", "text")]), ref_py, wrong_py),
        ts=pack("mentions.ts", ts_stub([("mentions", "text")]), ref_ts, wrong_ts),
    )


def recipient_header():
    ref_py = r'''class AppError(Exception):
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
'''
    wrong_py = r'''class AppError(Exception):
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
'''
    ref_ts = r'''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function emailOk(value) {
  if (typeof value !== "string" || value.includes(" ") || value.split("@").length !== 2) return false;
  const [local, domain] = value.split("@");
  if (!local || !domain || !domain.includes(".")) return false;
  return !domain.startsWith(".") && !domain.endsWith(".");
}

function readQuoted(value) {
  if (value[0] !== '"') throw new AppError("BAD_ADDRESS");
  let i = 1;
  let buf = "";
  while (i < value.length) {
    if (value[i] === "\\") {
      if (i + 1 >= value.length || (value[i + 1] !== "\\" && value[i + 1] !== '"')) throw new AppError("BAD_ADDRESS");
      buf += value[i + 1];
      i += 2;
      continue;
    }
    if (value[i] === '"') return [buf, i + 1];
    buf += value[i];
    i += 1;
  }
  throw new AppError("BAD_ADDRESS");
}

export function parse_address(value) {
  if (typeof value !== "string") throw new AppError("BAD_ADDRESS");
  value = value.trim();
  if (value.startsWith('"')) {
    const [name, index] = readQuoted(value);
    const rest = value.slice(index).trimStart();
    if (!rest.startsWith("<") || !rest.endsWith(">")) throw new AppError("BAD_ADDRESS");
    const email = rest.slice(1, -1).trim();
    if (!emailOk(email)) throw new AppError("BAD_ADDRESS");
    return { name, email };
  }
  if (!value.includes("<")) {
    if (!emailOk(value)) throw new AppError("BAD_ADDRESS");
    return { name: "", email: value };
  }
  const at = value.lastIndexOf("<");
  const name = value.slice(0, at).trim();
  const rest = value.slice(at + 1);
  if (!rest.endsWith(">") || !name) throw new AppError("BAD_ADDRESS");
  const email = rest.slice(0, -1).trim();
  if (!emailOk(email)) throw new AppError("BAD_ADDRESS");
  return { name, email };
}
'''
    wrong_ts = r'''export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function emailOk(value) {
  return typeof value === "string" && value.split("@").length === 2 && !value.includes(" ");
}

export function parse_address(value) {
  if (typeof value !== "string") throw new AppError("BAD_ADDRESS");
  value = value.trim();
  if (!value.includes("<")) {
    if (!emailOk(value)) throw new AppError("BAD_ADDRESS");
    return { name: "", email: value };
  }
  const at = value.indexOf("<");
  let name = value.slice(0, at).trim();
  if (name.startsWith('"') && name.endsWith('"')) name = name.slice(1, -1);
  const email = value.slice(at + 1).replace(/>$/, "").trim();
  if (!emailOk(email)) throw new AppError("BAD_ADDRESS");
  return { name, email };
}
'''
    cases = [
        case("named", "public", [step("parse_address", ["Ann <ann@ex.com>"], ret({"name": "Ann", "email": "ann@ex.com"}))]),
        case("bare", "public", [step("parse_address", ["ann@ex.com"], ret({"name": "", "email": "ann@ex.com"}))]),
        case("quoted_comma", "hidden", [step("parse_address", ['"Ann, Jr" <ann@ex.com>'], ret({"name": "Ann, Jr", "email": "ann@ex.com"}))]),
        case("escaped_quote", "hidden", [step("parse_address", ['"say \\"hi\\"" <a@b.co>'], ret({"name": 'say "hi"', "email": "a@b.co"}))]),
        case("unicode_name", "hidden", [step("parse_address", ["José <j@ex.com>"], ret({"name": "José", "email": "j@ex.com"}))]),
    ]
    return make_task(
        task_id="recipient-header",
        archetype="parsing",
        kind="implement",
        split="holdout",
        entry_py="address.py",
        entry_ts="address.ts",
        task_md="""
Add parse_address(value) for one mailbox. Return `{name, email}`. A bare email has an empty name. Otherwise the display name comes before an email in angle brackets. A display name that contains a comma or a quote is wrapped in double quotes. Inside those quotes, backslash escapes only `\\\\` and `\\"`. Unicode in the name is kept as code points.

An email is one @, a non-empty local part, no spaces, and a domain with a dot that does not start or end with a dot. Anything else is BAD_ADDRESS.
""",
        reasons=[
            ("quoted_comma", "The request says a display name with a comma is quoted, and the returned name does not include the wrapping quotes. The name is Ann, Jr."),
            ("escaped_quote", "Backslash-quote inside the display name is a literal quote. The name is say \"hi\"."),
            ("unicode_name", "The request says Unicode in the name is kept as code points. José stays José."),
        ],
        cases=cases,
        py=pack("address.py", py_stub([("parse_address", "value")]), ref_py, wrong_py),
        ts=pack("address.ts", ts_stub([("parse_address", "value")]), ref_ts, wrong_ts),
    )


def rule_expr():
    # Reuse the filter grammar in a smaller evaluator. The wrong parser binds AND looser.
    ref_py = FILTER_PY + '''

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
'''
    wrong_py = FILTER_WRONG_PY + '''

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
'''
    ref_ts = FILTER_TS + '''

const KINDS = { sku: "str", qty: "int", total: "int" };

function cmp(node, item) {
  const kind = KINDS[node.field];
  if (!kind) throw new AppError("BAD_RULE");
  if (kind === "str") {
    if (node.op !== "=" || typeof node.value !== "string") throw new AppError("BAD_RULE");
    return item[node.field] === node.value;
  }
  if (!Number.isInteger(node.value)) throw new AppError("BAD_RULE");
  const actual = item[node.field];
  if (node.op === ">") return actual > node.value;
  if (node.op === "<") return actual < node.value;
  if (node.op === ">=") return actual >= node.value;
  if (node.op === "<=") return actual <= node.value;
  if (node.op === "=") return actual === node.value;
  throw new AppError("BAD_RULE");
}

function evaluate(node, item) {
  if (node.type === "cmp") return cmp(node, item);
  if (node.type === "and") return node.factors.every((factor) => evaluate(factor, item));
  if (node.type === "or") return node.terms.some((term) => evaluate(term, item));
  throw new AppError("BAD_RULE");
}

export function rule_matches(rule, item) {
  let ast;
  try {
    ast = parse_filter(rule);
  } catch (err) {
    if (err && err.code === "EMPTY_QUERY") throw new AppError("BAD_RULE");
    throw err;
  }
  return { match: evaluate(ast, item) };
}
'''
    wrong_ts = FILTER_WRONG_TS + '''

function cmp(node, item) {
  if (node.field === "sku") return item.sku === node.value;
  const actual = item[node.field];
  if (node.op === ">") return actual > node.value;
  if (node.op === ">=") return actual >= node.value;
  if (node.op === "<") return actual < node.value;
  if (node.op === "<=") return actual <= node.value;
  if (node.op === "=") return actual === node.value;
  throw new AppError("BAD_RULE");
}

function evaluate(node, item) {
  if (node.type === "cmp") return cmp(node, item);
  if (node.type === "and") return node.factors.every((factor) => evaluate(factor, item));
  if (node.type === "or") return node.terms.some((term) => evaluate(term, item));
  throw new AppError("BAD_RULE");
}

export function rule_matches(rule, item) {
  return { match: evaluate(parse_filter(rule), item) };
}
'''
    item_a = {"sku": "A", "qty": 1, "total": 0}
    item_b = {"sku": "B", "qty": 2, "total": 0}
    cases = [
        case("sku_hit", "public", [step("rule_matches", ["sku:ABC", {"sku": "ABC", "qty": 1, "total": 0}], ret({"match": True}))]),
        case("sku_miss", "public", [step("rule_matches", ["sku:ZZZ", {"sku": "ABC", "qty": 1, "total": 0}], ret({"match": False}))]),
        case("simple_and", "public", [step("rule_matches", ["sku:ABC AND qty>=1", {"sku": "ABC", "qty": 1, "total": 0}], ret({"match": True}))]),
        case("and_tighter", "hidden", [step("rule_matches", ["sku:A OR sku:B AND qty>=2", item_a], ret({"match": True}))]),
        case("quoted_sku", "hidden", [step("rule_matches", ['sku:"A AND B"', {"sku": "A AND B", "qty": 1, "total": 0}], ret({"match": True}))]),
        case("qty_and", "hidden", [step("rule_matches", ["sku:A OR sku:B AND qty>=2", item_b], ret({"match": True}))]),
    ]
    return make_task(
        task_id="rule-expr",
        archetype="parsing",
        kind="implement",
        split="holdout",
        entry_py="rules.py",
        entry_ts="rules.ts",
        task_md="""
Add rule_matches(rule, item) for a discount rule. item is `{sku, qty, total}`. Return `{match: true}` or `{match: false}`.

The rule language matches the search box: AND binds tighter than OR, parentheses group, `sku:value` compares the sku string, and qty and total use >=, <=, >, <, or = against an integer. Quoted sku values use the same escapes as search (`\\\\` and `\\"`). `sku:A OR sku:B AND qty>=2` matches sku A even when qty is 1, because it is sku A OR (sku B AND qty >= 2).

Unknown fields, a string compared to qty, or a rule that does not parse is BAD_RULE.
""",
        reasons=[
            ("and_tighter", "The request says AND binds tighter than OR and that `sku:A OR sku:B AND qty>=2` matches sku A even when qty is 1."),
            ("quoted_sku", "A quoted sku is one value, including the word AND inside the quotes. The item sku is exactly A AND B."),
            ("qty_and", "sku B with qty 2 matches the AND term of the same rule, so the whole OR matches. This pins the evaluation, not only the sku A shortcut."),
        ],
        cases=cases,
        py=pack("rules.py", py_stub([("rule_matches", "rule, item")]), ref_py, wrong_py),
        ts=pack("rules.ts", ts_stub([("rule_matches", "rule, item")]), ref_ts, wrong_ts),
    )
