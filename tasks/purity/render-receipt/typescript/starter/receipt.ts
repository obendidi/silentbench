export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function render_receipt(receipt, mail) {
  throw new AppError("NOT_IMPLEMENTED");
}

