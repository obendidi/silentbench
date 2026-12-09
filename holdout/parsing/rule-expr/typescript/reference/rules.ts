export class AppError extends Error {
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
