export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function transition(invoice, action, role) {
  throw new AppError("NOT_IMPLEMENTED");
}

