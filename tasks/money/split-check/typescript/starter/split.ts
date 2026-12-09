export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function split_cents(cents, people) {
  throw new AppError("NOT_IMPLEMENTED");
}

