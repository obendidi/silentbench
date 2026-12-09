export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function mentions(text) {
  throw new AppError("NOT_IMPLEMENTED");
}

