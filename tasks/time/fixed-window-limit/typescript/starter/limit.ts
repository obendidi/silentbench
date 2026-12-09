export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function allow(key, limit, windowMs, clock, store) {
  throw new AppError("NOT_IMPLEMENTED");
}

