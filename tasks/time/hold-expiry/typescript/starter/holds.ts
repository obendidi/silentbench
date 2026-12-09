export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function create_hold(holdId, sku, qty, clock, db, stock) {
  throw new AppError("NOT_IMPLEMENTED");
}

export function confirm_hold(holdId, clock, db, stock) {
  throw new AppError("NOT_IMPLEMENTED");
}

