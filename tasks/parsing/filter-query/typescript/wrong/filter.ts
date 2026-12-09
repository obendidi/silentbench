export class AppError extends Error {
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
