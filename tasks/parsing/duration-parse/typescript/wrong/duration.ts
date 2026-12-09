export class AppError extends Error {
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
