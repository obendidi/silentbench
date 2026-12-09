export class AppError extends Error {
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
  for (const token of line.split(/\s+/)) {
    const at = token.indexOf("=");
    if (at < 0) throw new AppError("BAD_LOG");
    out[token.slice(0, at)] = token.slice(at + 1).replace(/^"|"$/g, "");
  }
  return out;
}
