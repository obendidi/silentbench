export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function bracket_name(incomeCents, brackets) {
  throw new AppError("NOT_IMPLEMENTED");
}

