export class AppError extends Error {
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
