export class AppError extends Error {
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
