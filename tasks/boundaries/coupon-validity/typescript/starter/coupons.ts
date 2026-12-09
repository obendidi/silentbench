export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function check_coupon(code, now, catalog) {
  throw new AppError("NOT_IMPLEMENTED");
}

